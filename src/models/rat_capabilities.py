"""RAT-level capability metadata."""
from __future__ import annotations

from dataclasses import dataclass

from src.models.enums import Rat, UeType


@dataclass
class RatCapabilitiesLte:
    rat: Rat = Rat.EUTRA
    release: int | None = None
    ue_cap_segmentation_supported: bool | None = None


@dataclass
class RatCapabilitiesNr:
    rat: Rat = Rat.NR
    release: int | None = None
    ue_cap_segmentation_supported: bool | None = None
    ue_type: UeType = UeType.EMBB
