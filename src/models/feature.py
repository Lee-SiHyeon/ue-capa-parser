"""Feature set models for NR/LTE."""
from __future__ import annotations

from dataclasses import dataclass, field

from src.models.enums import Mimo, Modulation


@dataclass
class FeaturePerCCLte:
    """LTE per-component-carrier feature."""
    index: int
    mimo_dl: Mimo = Mimo.NONE
    mimo_ul: Mimo = Mimo.NONE
    modulation_dl: Modulation = Modulation.NONE
    modulation_ul: Modulation = Modulation.NONE
    max_bw_dl: int = 0   # MHz
    max_bw_ul: int = 0


@dataclass
class FeaturePerCCNr:
    """NR per-component-carrier feature."""
    index: int
    mimo_dl: Mimo = Mimo.NONE
    mimo_ul: Mimo = Mimo.NONE
    modulation_dl: Modulation = Modulation.NONE
    modulation_ul: Modulation = Modulation.NONE
    max_bw_dl: int = 0
    max_bw_ul: int = 0
    max_scs: int = 0      # kHz
    bw_90mhz_supported: bool = False


@dataclass
class FeatureSet:
    """A DL/UL feature set pair referencing per-CC features."""
    index: int
    feature_per_cc_dl: list[int] = field(default_factory=list)   # indices into FeaturePerCC
    feature_per_cc_ul: list[int] = field(default_factory=list)


@dataclass
class FeatureSets:
    """Collection of feature sets and per-CC features for a RAT."""
    feature_sets_dl: list[FeatureSet] = field(default_factory=list)
    feature_sets_ul: list[FeatureSet] = field(default_factory=list)
    feature_per_cc_dl: list[FeaturePerCCLte | FeaturePerCCNr] = field(default_factory=list)
    feature_per_cc_ul: list[FeaturePerCCLte | FeaturePerCCNr] = field(default_factory=list)
