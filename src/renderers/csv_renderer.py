"""CSV renderer for Capabilities."""
from __future__ import annotations

import csv
import io

from src.models.band import BandNrDetails
from src.models.capabilities import Capabilities
from src.models.combo import ComboEnDc, ComboLte, ComboNr, ComboNrDc


def _combo_to_csv_row(combo: ComboLte | ComboNr | ComboEnDc | ComboNrDc, combo_type: str) -> dict[str, str]:
    """Convert a combo to a flat CSV row."""
    row: dict[str, str] = {
        "type": combo_type,
        "compact": combo.to_compact_str(),
        "cc_count": str(combo.component_count()),
        "bcs": combo.bcs().to_compact_str(),
    }
    # Add individual component details
    all_components = combo.master_components() + combo.secondary_components()
    for i, comp in enumerate(all_components):
        prefix = f"cc{i+1}_"
        row[f"{prefix}band"] = comp.to_compact_str()
        if hasattr(comp, "mimo_dl"):
            row[f"{prefix}mimo_dl"] = str(getattr(comp, "mimo_dl", ""))
            row[f"{prefix}mimo_ul"] = str(getattr(comp, "mimo_ul", ""))
        if hasattr(comp, "modulation_dl"):
            row[f"{prefix}mod_dl"] = str(getattr(comp, "modulation_dl", ""))
            row[f"{prefix}mod_ul"] = str(getattr(comp, "modulation_ul", ""))
    return row


def combos_to_csv(cap: Capabilities) -> str:
    """Render all combos as CSV."""
    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=["type", "compact", "cc_count", "bcs"])
    writer.writeheader()

    for combo in cap.lte_combos:
        writer.writerow(_combo_to_csv_row(combo, "LTE-CA"))
    for combo in cap.nr_combos:
        writer.writerow(_combo_to_csv_row(combo, "NR-CA"))
    for combo in cap.endc_combos:
        writer.writerow(_combo_to_csv_row(combo, "EN-DC"))
    for combo in cap.nrdc_combos:
        writer.writerow(_combo_to_csv_row(combo, "NR-DC"))

    return output.getvalue()


def nr_bands_to_csv(cap: Capabilities) -> str:
    """Render NR band details as CSV."""
    output = io.StringIO()
    fieldnames = ["band", "mimo_dl", "mimo_ul", "mod_dl", "mod_ul", "bw_90mhz", "power_class"]
    writer = csv.DictWriter(output, fieldnames=fieldnames)
    writer.writeheader()

    for band in cap.nr_bands:
        writer.writerow({
            "band": f"n{band.band}",
            "mimo_dl": str(band.mimo_dl),
            "mimo_ul": str(band.mimo_ul),
            "mod_dl": str(band.modulation_dl),
            "mod_ul": str(band.modulation_ul),
            "bw_90mhz": str(band.bw_90mhz_supported()),
            "power_class": str(band.power_class),
        })

    return output.getvalue()
