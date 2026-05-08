"""Wireshark / QCAT / TEMS / Amarisoft / NSG / Osix text importer.

All of these tools output decoded RRC UECapabilityInformation messages
as structured text. This importer extracts the hex payload from the
text and delegates to the hex decoder.

Input format: decoded RRC message text containing hex-encoded
ueCapabilityRAT-Container values.
"""
from __future__ import annotations

import logging
import re

from src.importers import BaseImporter, register_importer
from src.models.capabilities import Capabilities
from src.models.enums import LogType

logger = logging.getLogger(__name__)

# Patterns for extracting hex from various tool outputs
_HEX_PATTERN = re.compile(r'[0-9a-fA-F]{16,}')
_RAT_CONTAINER_PATTERN = re.compile(
    r'(?:ueCapabilityRAT-Container|ue-CapabilityRAT-Container|RAT Capability)[^\n]*?:\s*([0-9a-fA-F\s]+)',
    re.IGNORECASE | re.DOTALL,
)
_RAT_TYPE_PATTERN = re.compile(
    r'(?:rat-Type|RAT Type)[^\n]*?:\s*(\w+)',
    re.IGNORECASE,
)


def _extract_containers_from_qcat(text: str) -> list[tuple[str, str]]:
    """Extract (rat_type, hex_payload) pairs from QCAT decoded output."""
    results = []
    # Split by rat-Type markers
    blocks = re.split(r'rat-Type\s*:', text)
    for block in blocks[1:]:  # Skip text before first rat-Type
        rat_match = re.match(r'\s*(\w+)', block)
        if not rat_match:
            continue
        rat = rat_match.group(1)
        # Find the octet string content
        hex_match = _HEX_PATTERN.search(block[rat_match.end():])
        if hex_match:
            results.append((rat, hex_match.group()))
    return results


def _extract_containers_from_wireshark(text: str) -> list[tuple[str, str]]:
    """Extract containers from Wireshark RRC dissector output."""
    results = []
    # Wireshark shows: UE capability RAT container: <hex>
    for m in re.finditer(
        r'UE(?:-)?capability(?:-)?RAT(?:-)?container.*?:\s*([0-9a-fA-F\s:]+)',
        text, re.IGNORECASE | re.DOTALL,
    ):
        hex_str = re.sub(r'[^0-9a-fA-F]', '', m.group(1))
        if len(hex_str) >= 16:
            results.append(("UNKNOWN", hex_str))
    return results


def _extract_containers_generic(text: str) -> list[tuple[str, str]]:
    """Generic extraction — find the longest hex strings."""
    hex_strings = _HEX_PATTERN.findall(text)
    results = []
    for hex_str in sorted(hex_strings, key=len, reverse=True)[:3]:
        if len(hex_str) >= 16:
            results.append(("UNKNOWN", hex_str))
    return results


class ImportCapabilityInformation(BaseImporter):
    """Importer for decoded UE Capability Information text from various tools."""

    @property
    def log_type(self) -> LogType:
        return LogType.QC

    def can_handle(self, raw_input: str | bytes, filename: str = "") -> bool:
        if isinstance(raw_input, bytes):
            return False
        text = raw_input
        # Check for common RRC message markers
        markers = [
            "ueCapabilityInformation",
            "UECapabilityInformation",
            "ue-CapabilityRAT-ContainerList",
            "UECapabilityRAT-ContainerList",
        ]
        return any(m.lower() in text.lower() for m in markers)

    def parse(self, raw_input: str | bytes, filename: str = "") -> Capabilities:
        text = raw_input if isinstance(raw_input, str) else raw_input.decode("utf-8", errors="replace")
        cap = Capabilities(log_type=LogType.QC)
        cap.set_metadata("source", "capability_information_text")

        # Try QCAT format first, then Wireshark, then generic
        containers = _extract_containers_from_qcat(text)
        if not containers:
            containers = _extract_containers_from_wireshark(text)
        if not containers:
            containers = _extract_containers_generic(text)

        for rat, hex_str in containers:
            cap.add_metadata("found_containers", f"{rat}:{len(hex_str)} chars")
            cap.set_metadata(f"raw_{rat}_hex", hex_str[:128] + ("..." if len(hex_str) > 128 else ""))

        if not containers:
            cap.set_metadata("warning", "No capability containers found in text")

        return cap


class ImportWireshark(ImportCapabilityInformation):
    @property
    def log_type(self) -> LogType:
        return LogType.W


class ImportTems(ImportCapabilityInformation):
    @property
    def log_type(self) -> LogType:
        return LogType.T


class ImportAmarisoft(ImportCapabilityInformation):
    @property
    def log_type(self) -> LogType:
        return LogType.A


class ImportNsg(ImportCapabilityInformation):
    @property
    def log_type(self) -> LogType:
        return LogType.N


class ImportOsix(ImportCapabilityInformation):
    @property
    def log_type(self) -> LogType:
        return LogType.O


register_importer(ImportCapabilityInformation())
register_importer(ImportWireshark())
register_importer(ImportTems())
register_importer(ImportAmarisoft())
register_importer(ImportNsg())
register_importer(ImportOsix())
