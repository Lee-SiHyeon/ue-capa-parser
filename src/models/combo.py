"""Band combination (combo) models."""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field

from src.models.bcs import BCS, EmptyBCS
from src.models.component import ComponentLte, ComponentNr, IComponent
from src.models.uplink_tx_switch import UplinkTxSwitchConfig


@dataclass
class ICombo(ABC):
    """Base class for band combinations."""
    @abstractmethod
    def master_components(self) -> list[IComponent]: ...

    @abstractmethod
    def secondary_components(self) -> list[IComponent]: ...

    @abstractmethod
    def feature_set(self) -> int: ...

    @abstractmethod
    def bcs(self) -> BCS: ...

    @abstractmethod
    def to_compact_str(self) -> str: ...

    def component_count(self) -> int:
        return len(self.master_components()) + len(self.secondary_components())


@dataclass
class ComboLte(ICombo):
    """LTE Carrier Aggregation combo."""
    components: list[ComponentLte] = field(default_factory=list)
    _feature_set: int = 0
    _bcs: BCS = field(default_factory=EmptyBCS)

    def master_components(self) -> list[IComponent]:
        return list(self.components)  # type: ignore

    def secondary_components(self) -> list[IComponent]:
        return []

    def feature_set(self) -> int:
        return self._feature_set

    def bcs(self) -> BCS:
        return self._bcs

    def to_compact_str(self) -> str:
        s = "-".join(c.to_compact_str() for c in self.components)
        bcs_s = self._bcs.to_compact_str()
        return f"{s}-{bcs_s}" if bcs_s else s


@dataclass
class ComboNr(ICombo):
    """NR Carrier Aggregation combo."""
    components: list[ComponentNr] = field(default_factory=list)
    _feature_set: int = 0
    _bcs: BCS = field(default_factory=EmptyBCS)
    uplink_tx_switch: list[UplinkTxSwitchConfig] = field(default_factory=list)

    def master_components(self) -> list[IComponent]:
        return list(self.components)  # type: ignore

    def secondary_components(self) -> list[IComponent]:
        return []

    def feature_set(self) -> int:
        return self._feature_set

    def bcs(self) -> BCS:
        return self._bcs

    def to_compact_str(self) -> str:
        s = "-".join(c.to_compact_str() for c in self.components)
        bcs_s = self._bcs.to_compact_str()
        return f"{s}-{bcs_s}" if bcs_s else s


@dataclass
class ComboEnDc(ICombo):
    """EUTRA-NR Dual Connectivity (EN-DC) combo."""
    master_components_list: list[ComponentLte] = field(default_factory=list)
    secondary_components_list: list[ComponentNr] = field(default_factory=list)
    _feature_set: int = 0
    bcs_nr: BCS = field(default_factory=EmptyBCS)
    bcs_eutra: BCS = field(default_factory=EmptyBCS)
    bcs_intra_endc: BCS = field(default_factory=EmptyBCS)

    def master_components(self) -> list[IComponent]:
        return list(self.master_components_list)  # type: ignore

    def secondary_components(self) -> list[IComponent]:
        return list(self.secondary_components_list)  # type: ignore

    def feature_set(self) -> int:
        return self._feature_set

    def bcs(self) -> BCS:
        return self.bcs_nr

    def to_compact_str(self) -> str:
        lte = "-".join(c.to_compact_str() for c in self.master_components_list)
        nr = "-".join(c.to_compact_str() for c in self.secondary_components_list)
        parts = [p for p in [lte, nr] if p]
        return "-".join(parts)


@dataclass
class ComboNrDc(ICombo):
    """NR Dual Connectivity (NR-DC) combo — FR1 master + FR2 secondary."""
    master_components_list: list[ComponentNr] = field(default_factory=list)
    secondary_components_list: list[ComponentNr] = field(default_factory=list)
    _feature_set: int = 0
    _bcs: BCS = field(default_factory=EmptyBCS)

    def master_components(self) -> list[IComponent]:
        return list(self.master_components_list)  # type: ignore

    def secondary_components(self) -> list[IComponent]:
        return list(self.secondary_components_list)  # type: ignore

    def feature_set(self) -> int:
        return self._feature_set

    def bcs(self) -> BCS:
        return self._bcs

    def to_compact_str(self) -> str:
        fr1 = "-".join(c.to_compact_str() for c in self.master_components_list)
        fr2 = "-".join(c.to_compact_str() for c in self.secondary_components_list)
        parts = [p for p in [fr1, fr2] if p]
        return "-".join(parts)
