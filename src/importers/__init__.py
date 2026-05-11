# pyright: reportUnusedCallResult=false
"""Importer registry exports and built-in importer registration."""
from __future__ import annotations

from importlib import import_module

from .registry import (
    BaseImporter,
    RawCapabilityContainer,
    auto_detect_and_parse,
    get_importers,
    parse_qxdm_input,
    parse_with_type,
    register_importer,
)

for _module_name in (
    ".hdf_quts",
    ".qxdm",
    ".capability_info",
    ".hexdump",
):
    _ = import_module(_module_name, __name__)

__all__ = [
    "BaseImporter",
    "RawCapabilityContainer",
    "auto_detect_and_parse",
    "get_importers",
    "parse_qxdm_input",
    "parse_with_type",
    "register_importer",
]
