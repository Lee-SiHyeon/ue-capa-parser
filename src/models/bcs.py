"""Bandwidth Combination Set (BCS) models."""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass


class BCS(ABC):
    """Base class for Bandwidth Combination Set."""
    @abstractmethod
    def to_compact_str(self) -> str: ...

    @abstractmethod
    def to_int(self) -> int: ...


@dataclass(frozen=True)
class EmptyBCS(BCS):
    def to_compact_str(self) -> str:
        return ""
    def to_int(self) -> int:
        return 0


@dataclass(frozen=True)
class SingleBCS(BCS):
    value: int
    def to_compact_str(self) -> str:
        return f"BCS{self.value}"
    def to_int(self) -> int:
        return self.value


@dataclass(frozen=True)
class MultiBCS(BCS):
    values: tuple[int, ...]
    def to_compact_str(self) -> str:
        return f"BCS{'/'.join(str(v) for v in sorted(self.values))}"
    def to_int(self) -> int:
        return self.values[0] if self.values else 0


@dataclass(frozen=True)
class AllBCS(BCS):
    def to_compact_str(self) -> str:
        return "BCS*"
    def to_int(self) -> int:
        return -1
