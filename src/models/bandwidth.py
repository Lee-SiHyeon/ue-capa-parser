"""Bandwidth models."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class BandwidthLte:
    """LTE bandwidth in MHz."""
    value: int  # MHz: 1.4, 3, 5, 10, 15, 20

    def __str__(self) -> str:
        if self.value == 14:
            return "1.4"
        return str(self.value)


@dataclass(frozen=True)
class BwsNr:
    """NR bandwidth set per SCS."""
    scs: int        # SCS in kHz (15, 30, 60, 120, 240)
    bws_dl: tuple[int, ...]  # DL bandwidths in MHz
    bws_ul: tuple[int, ...]  # UL bandwidths in MHz
