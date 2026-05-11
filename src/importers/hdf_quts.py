# pyright: reportMissingTypeStubs=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportAny=false, reportExplicitAny=false
"""QUTS-backed HDF importer for UE capability extraction."""
from __future__ import annotations

import logging
import re
import sys
from pathlib import Path
from typing import Any, Callable

from src.decoders.asn1_pycrate import (
    decode_eutra_capability,
    decode_mrdc_capability,
    decode_nr_capability,
)
from src.decoders.eutra import normalize_eutra
from src.decoders.mrdc import normalize_mrdc
from src.decoders.nr import normalize_nr
from .registry import BaseImporter, register_importer
from src.models.capabilities import Capabilities
from src.models.enums import LogType

logger = logging.getLogger(__name__)

_QUTS_SDK_PATH = Path(r"C:\Program Files\Qualcomm\QUTS\Support\python")
_PRIMARY_LOG_CODES = ("0xB0CD", "0xB826")
_FALLBACK_RRC_LOG_CODES = ("0xB0C0", "0xB82B")
_ALL_LOG_CODES = _PRIMARY_LOG_CODES + _FALLBACK_RRC_LOG_CODES
_CONTAINER_PATTERN = re.compile(
    r"rat-Type\s+([A-Za-z-]+)\s*,\s*(?:ue-?CapabilityRAT-Container|ueCapabilityRAT-Container)\s+'([0-9A-F\s]+)'H",
    re.IGNORECASE | re.DOTALL,
)


def _load_quts_modules() -> tuple[Any, Any, Any]:
    """Import QUTS SDK modules only when needed."""
    if not _QUTS_SDK_PATH.exists():
        raise ImportError(f"QUTS SDK is not available at {_QUTS_SDK_PATH}")

    quts_path = str(_QUTS_SDK_PATH)
    if quts_path not in sys.path:
        sys.path.insert(0, quts_path)

    try:
        import QutsClient
        import Common.ttypes
        import LogSession.ttypes
    except ImportError as exc:
        raise ImportError(
            f"Failed to import QUTS SDK modules from {_QUTS_SDK_PATH}. "
            + "Verify the SDK installation."
        ) from exc

    return QutsClient, Common.ttypes, LogSession.ttypes


def _clean_hex(value: str) -> str:
    return re.sub(r"[^0-9A-Fa-f]", "", value)


def _merge_capabilities(target: Capabilities, incoming: Capabilities) -> None:
    """Merge decoded capability sections into one unified model."""
    target.lte_combos.extend(incoming.lte_combos)
    target.lte_bands.extend(incoming.lte_bands)
    target.nr_nsa_bands.extend(incoming.nr_nsa_bands)
    target.nr_sa_bands.extend(incoming.nr_sa_bands)
    target.nr_bands.extend(incoming.nr_bands)
    target.alt_tbs_indexes.extend(incoming.alt_tbs_indexes)
    target.endc_combos.extend(incoming.endc_combos)
    target.nr_combos.extend(incoming.nr_combos)
    target.nrdc_combos.extend(incoming.nrdc_combos)
    target.ue_cap_filters.extend(incoming.ue_cap_filters)
    target.rat_capabilities.extend(incoming.rat_capabilities)
    target.metadata.update(incoming.metadata)

    if incoming.lte_category_dl:
        target.lte_category_dl = incoming.lte_category_dl
    if incoming.lte_category_ul:
        target.lte_category_ul = incoming.lte_category_ul
    if not target.parser_version and incoming.parser_version:
        target.parser_version = incoming.parser_version
    if not target.timestamp and incoming.timestamp:
        target.timestamp = incoming.timestamp


def _decode_and_normalize(rat: str, hex_payload: str) -> Capabilities:
    """Decode a container hex payload and normalize it into Capabilities."""
    rat_key = rat.lower()
    decoder_map: dict[str, tuple[Callable[[str | bytes], dict[str, Any]], Callable[[dict[str, Any]], Capabilities]]] = {
        "eutra": (decode_eutra_capability, normalize_eutra),
        "nr": (decode_nr_capability, normalize_nr),
        "eutra-nr": (decode_mrdc_capability, normalize_mrdc),
    }

    if rat_key not in decoder_map:
        raise ValueError(f"Unsupported RAT container type: {rat}")

    decoder, normalizer = decoder_map[rat_key]
    decoded = decoder(hex_payload)
    return normalizer(decoded)


class ImportHDF(BaseImporter):
    """Importer for HDF files via the Qualcomm QUTS SDK."""

    @property
    def log_type(self) -> LogType:
        return LogType.HDF

    def can_handle(self, raw_input: str | bytes, filename: str = "") -> bool:
        _ = raw_input
        return filename.lower().endswith(".hdf")

    def parse(self, raw_input: str | bytes, filename: str = "") -> Capabilities:
        _ = raw_input
        if not filename:
            raise ValueError("HDF importer requires a filename")

        hdf_path = Path(filename)
        if not hdf_path.exists():
            raise ValueError(f"HDF file not found: {hdf_path}")

        packets = self._extract_packets(hdf_path)
        if not packets:
            raise ValueError("No matching HDF packets were returned by QUTS")

        final_cap = Capabilities(log_type=LogType.HDF)
        final_cap.set_metadata("source", "QUTS HDF")
        final_cap.set_metadata("hdf_path", str(hdf_path))
        final_cap.set_metadata("matched_packets", len(packets))

        unique_containers: list[tuple[str, str, str, str]] = []
        seen: set[tuple[str, str]] = set()
        packet_ids_seen: set[str] = set()

        for packet_id, packet_name, time_stamp, parsed_text in packets:
            packet_ids_seen.add(packet_id)
            for rat_type, hex_payload in self._extract_containers(parsed_text):
                key = (rat_type, hex_payload)
                if key in seen:
                    continue
                seen.add(key)
                unique_containers.append((packet_id, packet_name, time_stamp, rat_type))
                final_cap.set_metadata(f"raw_{rat_type.lower()}_hex", hex_payload)

                try:
                    decoded_cap = _decode_and_normalize(rat_type, hex_payload)
                except Exception as exc:
                    logger.debug("Failed to decode %s container from %s: %s", rat_type, packet_id, exc)
                    final_cap.add_metadata("decode_errors", f"{packet_id}/{rat_type}: {exc}")
                    continue

                _merge_capabilities(final_cap, decoded_cap)
                final_cap.add_metadata("decoded_rats", rat_type)
                final_cap.set_metadata(f"decoded_{rat_type.lower()}", "success")

        if not unique_containers:
            raise ValueError("No UE capability containers found in HDF parsed text")

        if not final_cap.metadata.get("decoded_rats"):
            raise ValueError("Found UE capability containers in HDF but could not decode any of them")

        final_cap.set_metadata("packet_ids", ", ".join(sorted(packet_ids_seen)))
        final_cap.set_metadata("unique_containers", len(unique_containers))
        first_packet = unique_containers[0]
        final_cap.add_metadata("first_packet", f"{first_packet[0]} {first_packet[1]}")
        final_cap.add_metadata("first_timestamp", first_packet[2] or "")
        return final_cap

    def _extract_packets(self, hdf_path: Path) -> list[tuple[str, str, str, str]]:
        """Open the HDF in QUTS and collect candidate packet parsed text."""
        QutsClient, CommonTypes, LogSessionTypes = _load_quts_modules()

        quts = None
        log_session = None
        try:
            quts = QutsClient.QutsClient("ue-capa-parser")
            log_session = quts.openLogSession([str(hdf_path)])
            devices = log_session.getDeviceList()
            if not devices:
                raise ValueError(f"No devices found in HDF: {hdf_path}")

            protocol_list = log_session.getProtocolList(devices[0].deviceHandle)
            diag_handle = next(
                packet.protocolHandle
                for packet in protocol_list
                if packet.protocolType == CommonTypes.ProtocolType.PROT_DIAG
            )

            diag_filter = CommonTypes.DiagPacketFilter(
                idOrNameMask={
                    CommonTypes.DiagPacketType.LOG_PACKET: [
                        CommonTypes.DiagIdFilterItem(idOrName=packet_id)
                        for packet_id in _ALL_LOG_CODES
                    ]
                }
            )
            data_filter = LogSessionTypes.DataPacketFilter(
                protocolHandleList=[diag_handle],
                diagFilter=diag_filter,
            )

            flags = (
                CommonTypes.DiagReturnFlags.PACKET_ID
                | CommonTypes.DiagReturnFlags.PACKET_NAME
                | CommonTypes.DiagReturnFlags.PARSED_TEXT
                | CommonTypes.DiagReturnFlags.SUMMARY_TEXT
                | CommonTypes.DiagReturnFlags.TIME_STAMP_STRING
            )
            return_config = LogSessionTypes.PacketReturnConfig(
                diagConfig=CommonTypes.DiagReturnConfig(flags=flags)
            )

            view_name = "uecap_hdf"
            log_session.createDataView(view_name, data_filter, return_config)

            packets: list[tuple[str, str, str, str]] = []
            begin_index = 0
            batch_size = 256

            while True:
                packet_range = LogSessionTypes.PacketRange(
                    beginIndex=begin_index,
                    endIndex=begin_index + batch_size - 1,
                )
                items = log_session.getDataViewItems(view_name, packet_range)
                if not items:
                    break

                for item in items:
                    diag_packet = getattr(item, "diagPacket", None)
                    if diag_packet is None:
                        continue
                    parsed_text = getattr(diag_packet, "parsedText", "") or ""
                    if not parsed_text:
                        continue
                    packets.append(
                        (
                            getattr(diag_packet, "packetId", "") or "",
                            getattr(diag_packet, "packetName", "") or "",
                            getattr(diag_packet, "timeStampString", "") or "",
                            parsed_text,
                        )
                    )

                begin_index += len(items)

            return packets
        finally:
            if log_session is not None:
                try:
                    log_session.removeDataView("uecap_hdf")
                except Exception:
                    pass
            if quts is not None:
                stop = getattr(quts, "stop", None)
                if callable(stop):
                    _ = stop()

    def _extract_containers(self, parsed_text: str) -> list[tuple[str, str]]:
        """Extract RAT container hex payloads from QUTS parsed text."""
        containers: list[tuple[str, str]] = []
        for match in _CONTAINER_PATTERN.finditer(parsed_text):
            rat_type = match.group(1).lower()
            hex_payload = _clean_hex(match.group(2))
            if hex_payload:
                containers.append((rat_type, hex_payload))
        return containers


register_importer(ImportHDF())
