"""UE-MRDC-Capability normalization.

Converts raw ASN.1 decoded dict into structured Capabilities model,
including EN-DC and NR-DC band combinations.
"""
from __future__ import annotations

import logging
from typing import Any

from src.models.bcs import EmptyBCS
from src.models.capabilities import Capabilities
from src.models.combo import ComboEnDc, ComboNrDc
from src.models.component import ComponentLte, ComponentNr
from src.models.enums import BwClass
from src.models.feature import FeatureSets

logger = logging.getLogger(__name__)


def normalize_mrdc(raw: dict[str, Any]) -> Capabilities:
    """Normalize decoded UE-MRDC-Capability dict into Capabilities model."""
    cap = Capabilities()

    rf = raw.get("rf-ParametersMRDC", raw.get("rf_ParametersMRDC", {}))

    # SupportedBandCombinationListEUTRA-NR (EN-DC combos)
    endc_list = rf.get("supportedBandCombinationListEUTRA-NR", [])
    for combo_raw in endc_list:
        combo = _normalize_endc_combo(combo_raw)
        if combo:
            cap.endc_combos.append(combo)

    # NR-DC combos (if present)
    nrdc_list = rf.get("supportedBandCombinationListNR-DC", [])
    for combo_raw in nrdc_list:
        combo = _normalize_nrdc_combo(combo_raw)
        if combo:
            cap.nrdc_combos.append(combo)

    return cap


def _normalize_endc_combo(combo_raw: dict | list) -> ComboEnDc | None:
    """Normalize an EN-DC band combination.

    EN-DC combos have both EUTRA (LTE) and NR components.
    Structure: bandList contains ComponentEntryEUTRA and ComponentEntryNR entries.
    """
    try:
        lte_components = []
        nr_components = []

        band_list = combo_raw
        if isinstance(combo_raw, dict):
            band_list = combo_raw.get("bandList", combo_raw.get("supportedBandList", []))

        if not isinstance(band_list, list):
            return None

        for entry in band_list:
            if isinstance(entry, dict):
                if "bandEUTRA" in entry or "band" in entry and "bandNR" not in entry:
                    lte_comp = _extract_eutra_component(entry)
                    if lte_comp:
                        lte_components.append(lte_comp)
                elif "bandNR" in entry:
                    nr_comp = _extract_nr_component(entry)
                    if nr_comp:
                        nr_components.append(nr_comp)
            elif isinstance(entry, list):
                # Heuristic: NR bands are > 256
                if len(entry) > 0 and isinstance(entry[0], int) and entry[0] > 256:
                    nr_comp = ComponentNr(band=entry[0])
                    nr_components.append(nr_comp)
                elif len(entry) > 0 and isinstance(entry[0], int):
                    lte_comp = ComponentLte(band=entry[0])
                    lte_components.append(lte_comp)

        if not lte_components and not nr_components:
            return None

        return ComboEnDc(
            master_components_list=lte_components,
            secondary_components_list=nr_components,
        )
    except Exception as e:
        logger.debug("Failed to normalize EN-DC combo: %s", e)
        return None


def _normalize_nrdc_combo(combo_raw: dict | list) -> ComboNrDc | None:
    """Normalize an NR-DC band combination (FR1 master + FR2 secondary)."""
    try:
        fr1_components = []
        fr2_components = []

        band_list = combo_raw
        if isinstance(combo_raw, dict):
            band_list = combo_raw.get("bandList", combo_raw.get("supportedBandList", []))

        if not isinstance(band_list, list):
            return None

        for entry in band_list:
            if isinstance(entry, dict):
                comp = _extract_nr_component(entry)
                if comp:
                    if comp.is_fr2:
                        fr2_components.append(comp)
                    else:
                        fr1_components.append(comp)
            elif isinstance(entry, list) and len(entry) > 0 and isinstance(entry[0], int):
                comp = ComponentNr(band=entry[0])
                if comp.is_fr2:
                    fr2_components.append(comp)
                else:
                    fr1_components.append(comp)

        if not fr1_components and not fr2_components:
            return None

        return ComboNrDc(
            master_components_list=fr1_components,
            secondary_components_list=fr2_components,
        )
    except Exception as e:
        logger.debug("Failed to normalize NR-DC combo: %s", e)
        return None


def _extract_eutra_component(entry: dict) -> ComponentLte | None:
    band = entry.get("bandEUTRA", entry.get("band", 0))
    bw_dl = entry.get("bandwidthClassDL", entry.get("bwClassDL", ""))
    bw_ul = entry.get("bandwidthClassUL", entry.get("bwClassUL", ""))
    return ComponentLte(
        band=int(band),
        bw_class_dl=BwClass(bw_dl) if bw_dl else BwClass.NONE,
        bw_class_ul=BwClass(bw_ul) if bw_ul else BwClass.NONE,
    )


def _extract_nr_component(entry: dict) -> ComponentNr | None:
    band = entry.get("bandNR", entry.get("band", 0))
    bw_dl = entry.get("bandwidthClassDL", entry.get("bwClassDL", ""))
    bw_ul = entry.get("bandwidthClassUL", entry.get("bwClassUL", ""))
    return ComponentNr(
        band=int(band),
        bw_class_dl=BwClass(bw_dl) if bw_dl else BwClass.NONE,
        bw_class_ul=BwClass(bw_ul) if bw_ul else BwClass.NONE,
    )
