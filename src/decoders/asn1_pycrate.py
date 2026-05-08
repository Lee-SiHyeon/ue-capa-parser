"""pycrate-based ASN.1 UPER decoder for 3GPP RRC messages.

This module wraps pycrate to decode UE-EUTRA-Capability, UE-NR-Capability,
and UE-MRDC-Capability from UPER-encoded hex/binary payloads.

pycrate objects never leave this module — callers receive only plain dicts.
"""
from __future__ import annotations

import logging
import os
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)

# ASN.1 definition base directory
_ASN1_DIR = Path(__file__).resolve().parent.parent.parent / "asn1" / "definition"

# Module-level cache for compiled ASN.1 modules
_compiled_modules: dict[str, Any] = {}


def _ensure_pycrate():
    """Lazily import pycrate components."""
    try:
        from pycrate.asn1.asnproc import ASN1Proc
        from pycrate.asn1.spec import ASN1Spec
        return ASN1Proc, ASN1Spec
    except ImportError:
        raise ImportError(
            "pycrate is required for ASN.1 decoding. "
            "Install it with: pip install pycrate"
        )


def _compile_module(module_name: str, asn_files: list[str]) -> Any:
    """Compile an ASN.1 module from source files.

    Caches the result so subsequent calls are instant.
    """
    if module_name in _compiled_modules:
        return _compiled_modules[module_name]

    ASN1Proc, ASN1Spec = _ensure_pycrate()

    proc = ASN1Proc()
    for asn_file in asn_files:
        filepath = _ASN1_DIR / asn_file
        if not filepath.exists():
            raise FileNotFoundError(f"ASN.1 file not found: {filepath}")
        proc.register_fp(str(filepath))

    proc.run()
    _compiled_modules[module_name] = proc
    logger.info("Compiled ASN.1 module '%s' from %d files", module_name, len(asn_files))
    return proc


def _get_type(proc: Any, type_name: str):
    """Retrieve a compiled ASN.1 type from a processed module."""
    # pycrate stores types in proc.types dict
    for mod_name, mod_types in proc.types.items():
        if type_name in mod_types:
            return mod_types[type_name]
    raise KeyError(f"ASN.1 type '{type_name}' not found in compiled modules")


def decode_eutra_capability(hex_payload: str | bytes) -> dict[str, Any]:
    """Decode UE-EUTRA-Capability from UPER hex/binary.

    Args:
        hex_payload: UPER-encoded hex string or bytes

    Returns:
        Decoded dict representation of UE-EUTRA-Capability
    """
    proc = _compile_module("EUTRA", [
        "lte-rrc/EUTRA-RRC-Definitions.asn",
        "lte-rrc/EUTRA-InterNodeDefinitions.asn",
    ])
    ue_type = _get_type(proc, "UE-EUTRA-Capability")
    raw = _to_bytes(hex_payload)
    ue_type.decode(raw)
    return ue_type.to_asn1()


def decode_nr_capability(hex_payload: str | bytes) -> dict[str, Any]:
    """Decode UE-NR-Capability from UPER hex/binary."""
    proc = _compile_module("NR", [
        "nr-rrc/NR-RRC-Definitions.asn",
        "nr-rrc/NR-InterNodeDefinitions.asn",
    ])
    ue_type = _get_type(proc, "UE-NR-Capability")
    raw = _to_bytes(hex_payload)
    ue_type.decode(raw)
    return ue_type.to_asn1()


def decode_mrdc_capability(hex_payload: str | bytes) -> dict[str, Any]:
    """Decode UE-MRDC-Capability from UPER hex/binary."""
    # MRDC uses types from both NR and LTE RRC definitions
    proc = _compile_module("MRDC", [
        "nr-rrc/NR-RRC-Definitions.asn",
        "nr-rrc/NR-InterNodeDefinitions.asn",
        "lte-rrc/EUTRA-RRC-Definitions.asn",
        "lte-rrc/EUTRA-InterNodeDefinitions.asn",
    ])
    ue_type = _get_type(proc, "UE-MRDC-Capability")
    raw = _to_bytes(hex_payload)
    ue_type.decode(raw)
    return ue_type.to_asn1()


def decode_rrc_container(hex_payload: str | bytes, rat: str) -> dict[str, Any]:
    """Decode a ueCapabilityRAT-Container payload.

    Args:
        hex_payload: UPER-encoded octet string
        rat: "EUTRA", "NR", or "EUTRA-NR"

    Returns:
        Decoded dict
    """
    if rat == "EUTRA":
        return decode_eutra_capability(hex_payload)
    elif rat == "NR":
        return decode_nr_capability(hex_payload)
    elif rat == "EUTRA-NR":
        return decode_mrdc_capability(hex_payload)
    else:
        raise ValueError(f"Unknown RAT type: {rat}")


def _to_bytes(payload: str | bytes) -> bytes:
    """Convert hex string or bytes to bytes."""
    if isinstance(payload, bytes):
        return payload
    # Strip common hex prefixes and whitespace
    cleaned = payload.strip()
    for prefix in ("0x", "0X"):
        if cleaned.startswith(prefix):
            cleaned = cleaned[2:]
    cleaned = cleaned.replace(" ", "").replace("\n", "").replace("\r", "")
    return bytes.fromhex(cleaned)
