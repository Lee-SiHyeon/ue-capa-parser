# pyright: reportMissingTypeStubs=false, reportUnknownParameterType=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportAny=false, reportExplicitAny=false
"""pycrate-based ASN.1 UPER decoder helpers.

pycrate is installed as namespace packages (``pycrate_asn1dir`` et al), and the
ASN.1 types exposed by those modules are singleton objects. Decode directly on
the singleton, then return only plain Python objects to callers.
"""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any


def _ensure_pycrate_types():
    """Lazily import the required pycrate ASN.1 singleton objects."""
    try:
        from pycrate_asn1dir.RRCLTE import EUTRA_RRC_Definitions
        from pycrate_asn1dir.RRCNR import NR_RRC_Definitions
    except ImportError as exc:
        raise ImportError(
            "pycrate namespace packages are required for ASN.1 decoding. "
            + "Install/verify pycrate_asn1dir, pycrate_asn1c, and pycrate_asn1rt."
        ) from exc

    return {
        "EUTRA": EUTRA_RRC_Definitions.UE_EUTRA_Capability,
        "NR": NR_RRC_Definitions.UE_NR_Capability,
        "EUTRA-NR": NR_RRC_Definitions.UE_MRDC_Capability,
    }


def _to_plain_python(value: Any) -> Any:
    """Recursively strip any non-plain wrapper objects from pycrate results."""
    if isinstance(value, Mapping):
        return {key: _to_plain_python(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_to_plain_python(item) for item in value]
    if isinstance(value, tuple):
        return tuple(_to_plain_python(item) for item in value)
    return value


def _decode_with_pycrate(rat: str, payload: str | bytes) -> dict[str, Any]:
    """Decode a UPER payload with the requested pycrate singleton type."""
    raw = _to_bytes(payload)
    asn1_type = _ensure_pycrate_types()[rat]
    asn1_type.from_uper(raw)
    decoded = _to_plain_python(asn1_type.get_val())
    if not isinstance(decoded, dict):
        raise TypeError(f"Decoded {rat} capability is not a dict: {type(decoded).__name__}")
    return decoded


def decode_eutra_capability(hex_payload: str | bytes) -> dict[str, Any]:
    """Decode UE-EUTRA-Capability from UPER hex or bytes."""
    return _decode_with_pycrate("EUTRA", hex_payload)


def decode_nr_capability(hex_payload: str | bytes) -> dict[str, Any]:
    """Decode UE-NR-Capability from UPER hex or bytes."""
    return _decode_with_pycrate("NR", hex_payload)


def decode_mrdc_capability(hex_payload: str | bytes) -> dict[str, Any]:
    """Decode UE-MRDC-Capability from UPER hex or bytes."""
    return _decode_with_pycrate("EUTRA-NR", hex_payload)


def decode_rrc_container(hex_payload: str | bytes, rat: str) -> dict[str, Any]:
    """Decode a ueCapabilityRAT-Container payload by RAT name."""
    if rat == "EUTRA":
        return decode_eutra_capability(hex_payload)
    if rat == "NR":
        return decode_nr_capability(hex_payload)
    if rat == "EUTRA-NR":
        return decode_mrdc_capability(hex_payload)
    raise ValueError(f"Unknown RAT type: {rat}")


def _to_bytes(payload: str | bytes) -> bytes:
    """Convert hex string or bytes input to bytes."""
    if isinstance(payload, bytes):
        return payload

    cleaned = payload.strip()
    for prefix in ("0x", "0X"):
        if cleaned.startswith(prefix):
            cleaned = cleaned[2:]
    cleaned = cleaned.replace(" ", "").replace("\n", "").replace("\r", "").replace("\t", "")
    return bytes.fromhex(cleaned)
