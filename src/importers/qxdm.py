"""QXDM diagnostic log parser for 0xB0CD and 0xB826 packets.

0xB0CD — LTE RRC Supported CA Combos
0xB826 — NR5G RRC Supported CA Combos

These are Qualcomm diagnostic log packets that contain RRC-level
UE capability information in binary format.
"""
from __future__ import annotations

import logging
import struct
from dataclasses import dataclass

from src.models.capabilities import Capabilities
from src.models.enums import LogType
from .registry import BaseImporter, register_importer

logger = logging.getLogger(__name__)

# Qualcomm diagnostic log codes
LOG_CODE_LTE_CA = 0xB0CD
LOG_CODE_NR_CA = 0xB826

# QXDM log header: log_code(2) + length(2) + timestamp(8) = 12 bytes min
QXDM_HEADER_SIZE = 12


@dataclass
class DiagLogPacket:
    """Parsed Qualcomm diagnostic log packet."""
    log_code: int
    length: int
    timestamp: int | None
    payload: bytes
    source: str = ""


def parse_qxdm_log_header(data: bytes, offset: int = 0) -> DiagLogPacket | None:
    """Parse a single QXDM log packet header.

    Qualcomm log packet structure (little-endian):
      - log_code: uint16 (full 16-bit Qualcomm log code)
      - length:   uint16 (total payload length after this field)
      - timestamp: uint64 (optional, depends on source)
    """
    if len(data) - offset < QXDM_HEADER_SIZE:
        return None

    log_code_raw = int(struct.unpack_from("<H", data, offset)[0])
    log_code = log_code_raw
    length = int(struct.unpack_from("<H", data, offset + 2)[0])
    ts_bytes = data[offset + 4: offset + QXDM_HEADER_SIZE]
    timestamp = int(struct.unpack_from("<Q", ts_bytes, 0)[0]) if len(ts_bytes) == 8 else None

    payload_start = offset + QXDM_HEADER_SIZE
    payload_end = payload_start + length
    if payload_end > len(data):
        logger.warning(
            "Incomplete QXDM packet at offset %d: declared %d bytes, available %d",
            offset, length, len(data) - payload_start,
        )
        return None

    return DiagLogPacket(
        log_code=log_code,
        length=length,
        timestamp=timestamp,
        payload=data[payload_start:payload_end],
    )


def extract_packets_from_binary(data: bytes) -> list[DiagLogPacket]:
    """Extract all QXDM log packets from binary data."""
    packets: list[DiagLogPacket] = []
    offset = 0
    while offset < len(data) - QXDM_HEADER_SIZE:
        pkt = parse_qxdm_log_header(data, offset)
        if pkt is None:
            break
        packets.append(pkt)
        offset += QXDM_HEADER_SIZE + pkt.length
    return packets


def extract_packets_from_hexdump(text: str) -> list[DiagLogPacket]:
    """Parse hexdump text containing QXDM packets.

    Handles various hexdump formats:
    - Raw hex: "0CDB0A00..."
    - QXDM formatted: "0B CD 0A 00 ..."
    - Line-prefixed: "0000: 0B CD 0A 00 ..."
    """
    # Strip common formatting
    lines = text.strip().splitlines()
    hex_chars: list[str] = []
    for line in lines:
        # Remove address prefixes like "0000: "
        if ":" in line and len(line.split(":")[0]) <= 8:
            line = line.split(":", 1)[1]
        # Remove ASCII column (after  |  or double-space+ASCII)
        if "|" in line:
            line = line.split("|")[0]
        # Keep only hex characters
        for ch in line.strip():
            if ch in "0123456789abcdefABCDEF":
                hex_chars.append(ch)

    if not hex_chars:
        return []

    raw = bytes.fromhex("".join(hex_chars))
    return extract_packets_from_binary(raw)


class Import0xB0CD(BaseImporter):
    """Importer for 0xB0CD LTE RRC Supported CA Combos (hexdump)."""

    @property
    def log_type(self) -> LogType:
        return LogType.QLTE

    def can_handle(self, raw_input: str | bytes, filename: str = "") -> bool:
        if filename and "b0cd" in filename.lower():
            return True
        # Check if the first packet is 0xB0CD
        if isinstance(raw_input, str):
            try:
                packets = extract_packets_from_hexdump(raw_input)
                return any(p.log_code == LOG_CODE_LTE_CA for p in packets)
            except Exception:
                return False
        try:
            packets = extract_packets_from_binary(raw_input)
            return any(p.log_code == LOG_CODE_LTE_CA for p in packets)
        except Exception:
            return False

    def parse(self, raw_input: str | bytes, filename: str = "") -> Capabilities:
        _ = filename
        if isinstance(raw_input, str):
            packets = extract_packets_from_hexdump(raw_input)
        else:
            packets = extract_packets_from_binary(raw_input)

        lte_packets = [p for p in packets if p.log_code == LOG_CODE_LTE_CA]
        if not lte_packets:
            raise ValueError("No 0xB0CD packets found in input")

        # Use the first valid packet
        pkt = lte_packets[0]
        cap = Capabilities(log_type=LogType.QLTE)
        cap.set_metadata("source", "0xB0CD hexdump")
        cap.set_metadata("log_size", len(pkt.payload))
        if pkt.timestamp:
            cap.timestamp = pkt.timestamp

        # The payload contains the LTE CA combo data
        # Actual combo parsing will be done in the normalization layer
        cap.set_metadata("raw_payload", pkt.payload.hex())
        return cap


class Import0xB826(BaseImporter):
    """Importer for 0xB826 NR5G RRC Supported CA Combos (hexdump)."""

    @property
    def log_type(self) -> LogType:
        return LogType.QNR

    def can_handle(self, raw_input: str | bytes, filename: str = "") -> bool:
        if filename and "b826" in filename.lower():
            return True
        if isinstance(raw_input, str):
            try:
                packets = extract_packets_from_hexdump(raw_input)
                return any(p.log_code == LOG_CODE_NR_CA for p in packets)
            except Exception:
                return False
        try:
            packets = extract_packets_from_binary(raw_input)
            return any(p.log_code == LOG_CODE_NR_CA for p in packets)
        except Exception:
            return False

    def parse(self, raw_input: str | bytes, filename: str = "") -> Capabilities:
        _ = filename
        if isinstance(raw_input, str):
            packets = extract_packets_from_hexdump(raw_input)
        else:
            packets = extract_packets_from_binary(raw_input)

        nr_packets = [p for p in packets if p.log_code == LOG_CODE_NR_CA]
        if not nr_packets:
            raise ValueError("No 0xB826 packets found in input")

        pkt = nr_packets[0]
        cap = Capabilities(log_type=LogType.QNR)
        cap.set_metadata("source", "0xB826 hexdump")
        cap.set_metadata("log_size", len(pkt.payload))
        if pkt.timestamp:
            cap.timestamp = pkt.timestamp

        cap.set_metadata("raw_payload", pkt.payload.hex())
        return cap


# Register importers
register_importer(Import0xB0CD())
register_importer(Import0xB826())
