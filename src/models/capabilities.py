"""Main Capabilities data model — the unified output of all importers."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any
from uuid import uuid4

from src.models.band import BandBoxed, BandLteDetails, BandNrDetails
from src.models.bcs import BCS
from src.models.combo import ComboEnDc, ComboLte, ComboNr, ComboNrDc
from src.models.enums import LogType
from src.models.filter import UeCapabilityFilterLte, UeCapabilityFilterNr
from src.models.rat_capabilities import RatCapabilitiesLte, RatCapabilitiesNr


@dataclass
class Capabilities:
    """Decoded UE capabilities — the main output of any importer."""
    # Band combinations
    lte_combos: list[ComboLte] = field(default_factory=list)
    lte_bands: list[BandLteDetails] = field(default_factory=list)
    nr_nsa_bands: list[BandBoxed] = field(default_factory=list)
    nr_sa_bands: list[BandBoxed] = field(default_factory=list)
    nr_bands: list[BandNrDetails] = field(default_factory=list)

    # LTE category
    lte_category_dl: int = 0
    lte_category_ul: int = 0

    # Alt TBS indexes
    alt_tbs_indexes: list[str] = field(default_factory=list)

    # Multi-RAT combos
    endc_combos: list[ComboEnDc] = field(default_factory=list)
    nr_combos: list[ComboNr] = field(default_factory=list)
    nrdc_combos: list[ComboNrDc] = field(default_factory=list)

    # Metadata
    log_type: LogType = LogType.INVALID
    ue_cap_filters: list[UeCapabilityFilterLte | UeCapabilityFilterNr] = field(default_factory=list)
    rat_capabilities: list[RatCapabilitiesLte | RatCapabilitiesNr] = field(default_factory=list)
    metadata: dict[str, str] = field(default_factory=dict)

    # Identity
    id: str = field(default_factory=lambda: str(uuid4()))
    parser_version: str = ""
    timestamp: int = 0

    def add_metadata(self, key: str, value: Any) -> None:
        if key in self.metadata:
            self.metadata[key] += f", {value}"
        else:
            self.metadata[key] = str(value)

    def set_metadata(self, key: str, value: Any) -> None:
        self.metadata[key] = str(value)


@dataclass
class MultiCapabilities:
    """Multiple Capabilities from a multi-input source (PCAP, QMDL, etc.)."""
    capabilities_list: list[Capabilities] = field(default_factory=list)
    description: str = ""
    id: str = field(default_factory=lambda: str(uuid4()))
