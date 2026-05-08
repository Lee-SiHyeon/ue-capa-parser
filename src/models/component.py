"""Component models for band combinations."""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass

from src.models.enums import BwClass, Mimo, Modulation


class IComponent(ABC):
    """Base component in a band combination."""
    @abstractmethod
    def to_compact_str(self) -> str: ...


@dataclass
class ComponentLte(IComponent):
    """LTE component carrier in a combo."""
    band: int
    bw_class_dl: BwClass = BwClass.NONE
    bw_class_ul: BwClass = BwClass.NONE
    mimo_dl: Mimo = Mimo.NONE
    mimo_ul: Mimo = Mimo.NONE
    modulation_dl: Modulation = Modulation.NONE
    modulation_ul: Modulation = Modulation.NONE

    def to_compact_str(self) -> str:
        parts = [str(self.band)]
        if self.bw_class_dl != BwClass.NONE:
            parts.append(self.bw_class_dl.value)
        return "".join(parts)


@dataclass
class ComponentNr(IComponent):
    """NR component carrier in a combo."""
    band: int
    bw_class_dl: BwClass = BwClass.NONE
    bw_class_ul: BwClass = BwClass.NONE
    mimo_dl: Mimo = Mimo.NONE
    mimo_ul: Mimo = Mimo.NONE
    modulation_dl: Modulation = Modulation.NONE
    modulation_ul: Modulation = Modulation.NONE
    bw_90mhz_supported: bool = False
    max_scs: int = 0         # kHz
    max_bw_dl: int = 0       # MHz
    max_bw_ul: int = 0       # MHz
    ul_tx_switch: bool = False

    @property
    def is_fr2(self) -> bool:
        return self.band > 256

    def to_compact_str(self) -> str:
        parts = [f"n{self.band}"]
        if self.bw_class_dl != BwClass.NONE:
            parts.append(self.bw_class_dl.value)
        return "".join(parts)
