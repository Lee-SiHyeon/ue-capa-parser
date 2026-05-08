"""Hexdump UE Capability importer.

Handles raw UPER hex dumps of UE-EUTRA-Capability, UE-NR-Capability,
and UE-MRDC-Capability. Supports separate hex inputs for each RAT container
(as the smartphonecombo.it parser does).
"""
from __future__ import annotations

import logging
import re

from src.decoders.asn1_pycrate import decode_eutra_capability, decode_nr_capability, decode_mrdc_capability
from src.importers import BaseImporter, register_importer
from src.models.capabilities import Capabilities
from src.models.enums import LogType

logger = logging.getLogger(__name__)


def _clean_hex(text: str) -> str:
    """Strip non-hex characters from a hex dump string."""
    text = re.sub(r'[^0-9a-fA-F]', '', text)
    return text


def _has_hex_content(text: str) -> bool:
    """Check if text contains at least 32 hex chars (16 bytes)."""
    cleaned = _clean_hex(text)
    return len(cleaned) >= 32


class ImportHexDump(BaseImporter):
    """Importer for raw UPER hex dumps."""

    @property
    def log_type(self) -> LogType:
        return LogType.H

    def can_handle(self, raw_input: str | bytes, filename: str = "") -> bool:
        if isinstance(raw_input, bytes):
            return len(raw_input) >= 16
        return _has_hex_content(raw_input)

    def parse(self, raw_input: str | bytes, filename: str = "") -> Capabilities:
        hex_str = raw_input if isinstance(raw_input, str) else raw_input.hex()
        hex_str = _clean_hex(hex_str)

        cap = Capabilities(log_type=LogType.H)
        cap.set_metadata("source", "hexdump")

        # Try to decode as each RAT type
        for rat, decoder in [
            ("EUTRA", decode_eutra_capability),
            ("NR", decode_nr_capability),
            ("EUTRA-NR", decode_mrdc_capability),
        ]:
            try:
                decoded = decoder(hex_str)
                cap.set_metadata(f"decoded_{rat}", "success")
                cap.set_metadata(f"raw_{rat}_hex", hex_str[:64] + "...")
                # Store raw decoded dict for normalization layer
                cap.add_metadata("decoded_rats", rat)
                # TODO: pass to normalization
                break
            except Exception as e:
                logger.debug("Failed to decode as %s: %s", rat, e)
                continue

        return cap


class ImportMultiHexDump(BaseImporter):
    """Importer for separate hex dumps (EUTRA + NR + MRDC) in one submission.

    Input format: text with sections like:
        [EUTRA]
        <hex>
        [NR]
        <hex>
        [MRDC]
        <hex>
    Or three separate hex strings passed in order.
    """

    @property
    def log_type(self) -> LogType:
        return LogType.H

    def can_handle(self, raw_input: str | bytes, filename: str = "") -> bool:
        if isinstance(raw_input, bytes):
            return False
        return "[EUTRA]" in raw_input or "[NR]" in raw_input or "[MRDC]" in raw_input

    def parse(self, raw_input: str | bytes, filename: str = "") -> Capabilities:
        text = raw_input if isinstance(raw_input, str) else raw_input.decode("utf-8", errors="replace")
        cap = Capabilities(log_type=LogType.H)
        cap.set_metadata("source", "multi-hexdump")

        sections = self._split_sections(text)
        for rat, hex_content in sections.items():
            hex_clean = _clean_hex(hex_content)
            if len(hex_clean) < 16:
                continue
            cap.set_metadata(f"raw_{rat}_hex", hex_clean[:64] + "...")

        return cap

    def _split_sections(self, text: str) -> dict[str, str]:
        """Split multi-section hexdump into per-RAT sections."""
        sections: dict[str, str] = {}
        current_rat = None
        current_lines: list[str] = []

        for line in text.splitlines():
            stripped = line.strip()
            if stripped.startswith("[") and stripped.endswith("]"):
                if current_rat and current_lines:
                    sections[current_rat] = "\n".join(current_lines)
                current_rat = stripped[1:-1]
                current_lines = []
            elif current_rat:
                current_lines.append(stripped)

        if current_rat and current_lines:
            sections[current_rat] = "\n".join(current_lines)

        return sections


register_importer(ImportHexDump())
register_importer(ImportMultiHexDump())
