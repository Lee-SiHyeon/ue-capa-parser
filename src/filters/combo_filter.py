"""Sqimway-style filtering and sorting for band combinations.

Supports:
- Sort by bands
- Filter by: None, Uplink, 1CC, 2CC, 3CC, 4CC, 5CC, 6CC+
- Filter by specific band presence
- Filter by combo type (LTE-CA, NR-CA, EN-DC, NR-DC)
"""
from __future__ import annotations

from src.models.band import BandBoxed
from src.models.capabilities import Capabilities
from src.models.combo import ComboEnDc, ComboLte, ComboNr, ComboNrDc, ICombo


class ComboFilter:
    """Filter and sort band combinations (sqimway-style)."""

    def __init__(self, cap: Capabilities):
        self._cap = cap

    def get_all_combos(self) -> list[tuple[str, ICombo]]:
        """Get all combos with their type label."""
        result: list[tuple[str, ICombo]] = []
        for c in self._cap.lte_combos:
            result.append(("LTE-CA", c))
        for c in self._cap.nr_combos:
            result.append(("NR-CA", c))
        for c in self._cap.endc_combos:
            result.append(("EN-DC", c))
        for c in self._cap.nrdc_combos:
            result.append(("NR-DC", c))
        return result

    def filter_by_cc_count(self, cc_count: int | None = None) -> list[tuple[str, ICombo]]:
        """Filter combos by component carrier count.

        Args:
            cc_count: None for all, 1/2/3/4/5/6 for specific, 7+ for "6CC+"
        """
        combos = self.get_all_combos()
        if cc_count is None:
            return combos
        return [(t, c) for t, c in combos if c.component_count() == cc_count]

    def filter_by_band(self, band: int) -> list[tuple[str, ICombo]]:
        """Filter combos containing a specific band number."""
        combos = self.get_all_combos()
        result = []
        for label, combo in combos:
            for comp in combo.master_components() + combo.secondary_components():
                if hasattr(comp, "band") and comp.band == band:
                    result.append((label, combo))
                    break
        return result

    def filter_uplink(self) -> list[tuple[str, ICombo]]:
        """Filter combos that have UL CA (more than 1 UL component or UL bandwidth class set)."""
        from src.models.enums import BwClass
        combos = self.get_all_combos()
        result = []
        for label, combo in combos:
            ul_components = 0
            all_components = combo.master_components() + combo.secondary_components()
            for comp in all_components:
                if hasattr(comp, "bw_class_ul") and comp.bw_class_ul != BwClass.NONE:
                    ul_components += 1
            if ul_components >= 2:
                result.append((label, combo))
        return result

    def filter_by_type(self, combo_type: str) -> list[tuple[str, ICombo]]:
        """Filter by combo type label (LTE-CA, NR-CA, EN-DC, NR-DC)."""
        combos = self.get_all_combos()
        return [(t, c) for t, c in combos if t == combo_type]

    def sort_by_bands(self, combos: list[tuple[str, ICombo]] | None = None) -> list[tuple[str, ICombo]]:
        """Sort combos by band numbers (ascending)."""
        if combos is None:
            combos = self.get_all_combos()

        def sort_key(item: tuple[str, ICombo]) -> tuple:
            _, combo = item
            bands = []
            for comp in combo.master_components() + combo.secondary_components():
                if hasattr(comp, "band"):
                    bands.append(comp.band)
            return (tuple(sorted(bands)),)

        return sorted(combos, key=sort_key)

    def apply(
        self,
        sort_by_band: bool = True,
        filter_cc: int | None = None,
        filter_band: int | None = None,
        filter_uplink_only: bool = False,
        filter_type: str | None = None,
    ) -> list[tuple[str, ICombo]]:
        """Apply all filters and sorting in one call.

        Args:
            sort_by_band: Sort results by band number
            filter_cc: Filter by CC count (None=all, 1-6)
            filter_band: Filter by specific band number
            filter_uplink_only: Only show UL CA combos
            filter_type: Filter by combo type (LTE-CA, NR-CA, EN-DC, NR-DC)

        Returns:
            List of (type_label, combo) tuples
        """
        combos = self.get_all_combos()

        if filter_type:
            combos = [(t, c) for t, c in combos if t == filter_type]

        if filter_cc is not None:
            combos = [(t, c) for t, c in combos if c.component_count() == filter_cc]

        if filter_band is not None:
            new_combos = []
            for label, combo in combos:
                for comp in combo.master_components() + combo.secondary_components():
                    if hasattr(comp, "band") and comp.band == filter_band:
                        new_combos.append((label, combo))
                        break
            combos = new_combos

        if filter_uplink_only:
            from src.models.enums import BwClass
            ul_combos = []
            for label, combo in combos:
                ul_count = sum(
                    1 for comp in combo.master_components() + combo.secondary_components()
                    if hasattr(comp, "bw_class_ul") and comp.bw_class_ul != BwClass.NONE
                )
                if ul_count >= 2:
                    ul_combos.append((label, combo))
            combos = ul_combos

        if sort_by_band:
            combos = self.sort_by_bands(combos)

        return combos
