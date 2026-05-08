"""UE-EUTRA-Capability normalization.

Converts raw ASN.1 decoded dict into structured Capabilities model.
"""
from __future__ import annotations

import logging
from typing import Any

from src.models.band import BandBoxed, BandLteDetails
from src.models.bcs import AllBCS, EmptyBCS, MultiBCS, SingleBCS
from src.models.capabilities import Capabilities
from src.models.combo import ComboLte
from src.models.component import ComponentLte
from src.models.enums import BwClass, Mimo, Modulation
from src.models.feature import FeaturePerCCLte, FeatureSets
from src.models.filter import UeCapabilityFilterLte
from src.models.rat_capabilities import RatCapabilitiesLte

logger = logging.getLogger(__name__)


def normalize_eutra(raw: dict[str, Any]) -> Capabilities:
    """Normalize decoded UE-EUTRA-Capability dict into Capabilities model."""
    cap = Capabilities()

    # UE Category
    cap.lte_category_dl = raw.get("ue-Category", raw.get("ue-CategoryDL", 0))
    cap.lte_category_ul = raw.get("ue-CategoryUL", 0)

    # RAT capabilities
    release = raw.get("ue-Category-v1020")
    cap.rat_capabilities.append(RatCapabilitiesLte(
        release=_extract_release(raw),
        ue_cap_segmentation_supported=raw.get("ueCapSegmentationSupported"),
    ))

    # Feature sets (index tables for later combo resolution)
    feature_sets = _extract_feature_sets(raw)

    # Supported band combinations (CA combos)
    band_combos = raw.get("supportedBandCombination", raw.get("supportedBandCombination-r4", []))
    for combo_raw in band_combos:
        combo = _normalize_lte_combo(combo_raw, feature_sets)
        if combo:
            cap.lte_combos.append(combo)

    # Per-band details
    band_list = raw.get("supportedBandListEUTRA", [])
    for band_raw in band_list:
        details = _normalize_lte_band(band_raw)
        if details:
            cap.lte_bands.append(details)

    # NR NSA/SA bands from EUTRA container
    for field, target in [
        ("nr-NetworkSharingBandListEUTRA", cap.nr_nsa_bands),
    ]:
        for entry in raw.get(field, []):
            band = _extract_band_nr_from_eutra(entry)
            if band:
                target.append(band)

    return cap


def _extract_release(raw: dict) -> int | None:
    """Try to determine the 3GPP release from extension fields."""
    # The presence of release-specific extension fields indicates the release
    release_indicators = [
        ("ue-Category-v1020", 10),
        ("supportedBandCombination-v1090", 10),
        ("ue-Category-v1130", 11),
        ("supportedBandCombination-v11a0", 11),
        ("ue-Category-v1250", 12),
        ("supportedBandCombination-v12a0", 12),
        ("ue-Category-v1310", 13),
        ("supportedBandCombination-v13a0", 13),
        ("supportedBandCombination-v1430", 14),
        ("supportedBandCombination-v15a0", 15),
    ]
    max_release = 8  # Base release
    for field, release in release_indicators:
        if field in raw and raw[field] is not None:
            max_release = max(max_release, release)
    return max_release


def _extract_feature_sets(raw: dict) -> FeatureSets:
    """Build feature set lookup tables."""
    fs = FeatureSets()

    # EUTRA feature sets are defined in supportedFeatureSetEUTRA
    # and referenced by index in band combinations
    for entry in raw.get("supportedFeatureSetEUTRA", []):
        # Each entry maps to a FeatureSet with DL/UL per-CC indices
        pass  # Will be populated during full ASN.1 decode

    return fs


def _normalize_lte_combo(combo_raw: dict | list, feature_sets: FeatureSets) -> ComboLte | None:
    """Normalize a single LTE band combination entry."""
    try:
        # Band combination structure varies by release
        # Core: list of band entries, each with bandEUTRA + capabilities
        components = []

        band_list = combo_raw
        if isinstance(combo_raw, dict):
            band_list = combo_raw.get("bandList", combo_raw.get("supportedBandList", []))

        if not isinstance(band_list, list):
            return None

        for entry in band_list:
            comp = _extract_lte_component(entry)
            if comp:
                components.append(comp)

        if not components:
            return None

        return ComboLte(components=components)
    except Exception as e:
        logger.debug("Failed to normalize LTE combo: %s", e)
        return None


def _extract_lte_component(entry: dict | list) -> ComponentLte | None:
    """Extract a ComponentLte from a band combination entry."""
    if isinstance(entry, list):
        # Some releases use SEQUENCE OF
        if len(entry) > 0 and isinstance(entry[0], (int, str)):
            band = int(entry[0])
            bw_dl = BwClass(entry[1]) if len(entry) > 1 else BwClass.NONE
            return ComponentLte(band=band, bw_class_dl=bw_dl)
        return None

    if isinstance(entry, dict):
        band = entry.get("bandEUTRA", entry.get("band", 0))
        bw_dl = entry.get("bandwidthClassDL", entry.get("bwClassDL", ""))
        bw_ul = entry.get("bandwidthClassUL", entry.get("bwClassUL", ""))
        return ComponentLte(
            band=int(band),
            bw_class_dl=BwClass(bw_dl) if bw_dl else BwClass.NONE,
            bw_class_ul=BwClass(bw_ul) if bw_ul else BwClass.NONE,
        )

    return None


def _normalize_lte_band(band_raw: dict) -> BandLteDetails | None:
    """Extract per-band LTE details."""
    try:
        band = band_raw.get("bandEUTRA", band_raw.get("band", 0))
        mimo_dl = _parse_mimo(band_raw.get("supportedMIMO-CapabilityDL", {}))
        mimo_ul = _parse_mimo(band_raw.get("supportedMIMO-CapabilityUL", {}))
        return BandLteDetails(
            band=int(band),
            mimo_dl=mimo_dl,
            mimo_ul=mimo_ul,
        )
    except Exception:
        return None


def _parse_mimo(raw: dict | int) -> Mimo:
    """Parse MIMO capability from ASN.1 decoded value."""
    if isinstance(raw, int):
        return Mimo(raw)
    if isinstance(raw, dict):
        # ASN.1 choice: { "twoLayers": null } or { "fourLayers": null }
        for key in ("eightLayers", "fourLayers", "twoLayers", "oneLayer"):
            if key in raw:
                return {
                    "oneLayer": Mimo.ONE,
                    "twoLayers": Mimo.TWO,
                    "fourLayers": Mimo.FOUR,
                    "eightLayers": Mimo.EIGHT,
                }[key]
    return Mimo.NONE


def _extract_band_nr_from_eutra(entry: dict) -> BandBoxed | None:
    """Extract NR band number from EUTRA container reference."""
    try:
        band = entry.get("bandNR", entry.get("band", 0))
        return BandBoxed(band=int(band))
    except Exception:
        return None
