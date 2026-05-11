"""Importer protocol base and registry."""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from src.models.capabilities import Capabilities, MultiCapabilities
from src.models.enums import LogType


@dataclass
class RawCapabilityContainer:
    """Raw extracted capability blob before ASN.1 decoding."""

    payload: bytes
    rat: str
    source: str
    log_type: LogType = LogType.INVALID
    metadata: dict[str, object] | None = None


class BaseImporter(ABC):
    """Abstract base for all input format importers."""

    @property
    @abstractmethod
    def log_type(self) -> LogType:
        """The log type this importer handles."""

    @abstractmethod
    def can_handle(self, raw_input: str | bytes, filename: str = "") -> bool:
        """Return True if this importer can parse the given input."""

    @abstractmethod
    def parse(self, raw_input: str | bytes, filename: str = "") -> Capabilities:
        """Parse input and return a Capabilities object."""

    def parse_multi(self, raw_input: str | bytes, filename: str = "") -> MultiCapabilities:
        """Parse input that may contain multiple capabilities."""
        return MultiCapabilities(capabilities_list=[self.parse(raw_input, filename)])


_IMPORTERS: list[BaseImporter] = []


def register_importer(importer: BaseImporter) -> None:
    _IMPORTERS.append(importer)


def get_importers() -> list[BaseImporter]:
    return list(_IMPORTERS)


def auto_detect_and_parse(
    raw_input: str | bytes,
    filename: str = "",
) -> Capabilities | MultiCapabilities:
    """Try all registered importers and return the first successful parse."""
    for importer in _IMPORTERS:
        if importer.can_handle(raw_input, filename):
            return importer.parse_multi(raw_input, filename)
    raise ValueError("No importer could handle the given input")


def parse_with_type(
    log_type: LogType,
    raw_input: str | bytes,
    filename: str = "",
) -> Capabilities | MultiCapabilities:
    """Parse with a specific importer identified by log type."""
    matching_importers = [importer for importer in _IMPORTERS if importer.log_type == log_type]
    for importer in matching_importers:
        if importer.can_handle(raw_input, filename):
            return importer.parse_multi(raw_input, filename)

    if len(matching_importers) == 1:
        return matching_importers[0].parse_multi(raw_input, filename)

    raise ValueError(f"No importer registered for log type: {log_type}")


def parse_qxdm_input(
    raw_input: str | bytes,
    filename: str = "",
) -> Capabilities | MultiCapabilities:
    """Parse QXDM-family inputs, preferring HDF/QUTS for .hdf files."""
    qxdm_log_types = {LogType.HDF, LogType.QLTE, LogType.QNR}

    if filename.lower().endswith(".hdf"):
        return parse_with_type(LogType.HDF, raw_input, filename)

    for importer in _IMPORTERS:
        if importer.log_type in qxdm_log_types and importer.can_handle(raw_input, filename):
            return importer.parse_multi(raw_input, filename)

    raise ValueError("No QXDM importer could handle the given input")
