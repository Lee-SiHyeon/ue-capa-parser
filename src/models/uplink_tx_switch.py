"""Uplink TX switch configuration for NR."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class UplinkTxSwitchConfig:
    """NR uplink TX switch option (TS 38.331)."""
    switch_position: int  # 1 or 2
    supported_tx_switch: tuple[str, ...]  # e.g. ("n77", "n78")
