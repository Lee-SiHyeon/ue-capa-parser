"""Per-band detail models."""
from __future__ import annotations

from dataclasses import dataclass, field

from src.models.bandwidth import BwsNr
from src.models.enums import Mimo, Modulation


@dataclass
class BandBoxed:
    """Simple band reference (band number only)."""
    band: int


@dataclass
class BandLteDetails:
    """Detailed per-band LTE capability."""
    band: int
    mimo_dl: Mimo = Mimo.NONE
    mimo_ul: Mimo = Mimo.NONE
    modulation_dl: Modulation = Modulation.NONE
    modulation_ul: Modulation = Modulation.NONE
    power_class: int = 0


@dataclass
class BandNrDetails:
    """Detailed per-band NR capability."""
    band: int
    mimo_dl: Mimo = Mimo.NONE
    mimo_ul: Mimo = Mimo.NONE
    modulation_dl: Modulation = Modulation.NONE
    modulation_ul: Modulation = Modulation.NONE
    max_uplink_duty_cycle: int = 0
    power_class: int = 0
    bandwidths: list[BwsNr] = field(default_factory=list)
    rate_matching_lte_crs: bool = False

    @property
    def is_fr2(self) -> bool:
        return self.band > 256

    def bw_90mhz_supported(self) -> bool:
        return any(90 in bws.bws_dl or 90 in bws.bws_ul for bws in self.bandwidths)

    def bws_to_string(self) -> str:
        dl = "; ".join(
            f"{bws.scs}kHz: {', '.join(str(b) for b in bws.bws_dl)}"
            for bws in self.bandwidths if bws.bws_dl
        )
        ul = "; ".join(
            f"{bws.scs}kHz: {', '.join(str(b) for b in bws.bws_ul)}"
            for bws in self.bandwidths if bws.bws_ul
        )
        parts = []
        if dl:
            parts.append(f"BwDL:[{dl}]")
        if ul:
            parts.append(f"BwUL:[{ul}]")
        return f"n{self.band} {' '.join(parts)}".strip()
