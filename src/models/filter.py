"""UE Capability filter models."""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class UeCapabilityFilterLte:
    """LTE UE capability filtering parameters."""
    dl_max_ccs: int = 0
    ul_max_ccs: int = 0
    # Additional filter fields extracted from UE-EUTRA-Capability
    fields: dict[str, object] = field(default_factory=dict)


@dataclass
class UeCapabilityFilterNr:
    """NR UE capability filtering parameters."""
    dl_max_ccs: int = 0
    ul_max_ccs: int = 0
    fields: dict[str, object] = field(default_factory=dict)
