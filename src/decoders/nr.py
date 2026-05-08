"""UE-NR-Capability normalization.

Converts raw ASN.1 decoded dict into structured Capabilities model.
"""
from __future__ import annotations

import logging
from typing import Any

from src.models.band import BandNrDetails
from src.models.bandwidth import BwsNr
from src.models.bcs import EmptyBCS
from src.models.capabilities import Capabilities
from src.models.combo import ComboNr
from src.models.component import ComponentNr
from src.models.enums import BwClass, Mimo, Modulation
from src.models.feature import FeaturePerCCNr, FeatureSets
from src.models.rat_capabilities import RatCapabilitiesNr, UeType

logger = logging.getLogger(__name__)


def normalize_nr(raw: dict[str, Any]) -> Capabilities:
    """Normalize decoded UE-NR-Capability dict into Capabilities model."""
    cap = Capabilities()

    # RAT capabilities
    ue_type = UeType.EMBB
    if raw.get("ue-Type") == "redCapRAI-R17" or raw.get("redCapRAI-r17"):
        ue_type = UeType.RED_CAP_R17

    cap.rat_capabilities.append(RatCapabilitiesNr(
        release=_extract_nr_release(raw),
        ue_cap_segmentation_supported=raw.get("ueCapSegmentationSupported"),
        ue_type=ue_type,
    ))

    # Feature sets
    feature_sets = _extract_nr_feature_sets(raw)

    # Per-band NR details
    rf_params = raw.get("rf-Parameters", raw.get("rf_Parameters", {}))
    supported_bands = rf_params.get("supportedBandCombinationList", rf_params.get("supportedBandListNR", []))

    # Actually, supportedBandListNR is under rf-Parameters
    band_list = rf_params.get("supportedBandListNR", [])
    for band_raw in band_list:
        details = _normalize_nr_band(band_raw)
        if details:
            cap.nr_bands.append(details)

    # Band combinations
    band_combos = rf_params.get("supportedBandCombinationList", [])
    for combo_raw in band_combos:
        combo = _normalize_nr_combo(combo_raw, feature_sets)
        if combo:
            cap.nr_combos.append(combo)

    return cap


def _extract_nr_release(raw: dict) -> int | None:
    """Determine NR RRC release from extension fields."""
    release_indicators = [
        ("rateMatchingLTE-CRS-r16", 16),
        ("ue-PowerClass-r16", 16),
        ("supportedBandCombinationList-v1540", 15),
        ("supportedBandListNR-v1540", 15),
        ("ue-PowerClass-v1700", 17),
        ("redCapRAI-r17", 17),
    ]
    max_release = 15
    for field, release in release_indicators:
        if field in raw and raw[field] is not None:
            max_release = max(max_release, release)
    return max_release


def _extract_nr_feature_sets(raw: dict) -> FeatureSets:
    """Build NR feature set lookup tables."""
    fs = FeatureSets()
    rf = raw.get("rf-Parameters", raw.get("rf_Parameters", {}))

    # FeatureSetPerCC
    for i, entry in enumerate(rf.get("featureSetPerCC-List", [])):
        fcc = _normalize_feature_per_cc_nr(entry, i)
        if fcc:
            if entry.get("direction", "dl").lower() == "dl" or "supportedBandwidthDL" in entry:
                fs.feature_per_cc_dl.append(fcc)
            else:
                fs.feature_per_cc_ul.append(fcc)

    return fs


def _normalize_feature_per_cc_nr(entry: dict, index: int) -> FeaturePerCCNr | None:
    try:
        return FeaturePerCCNr(
            index=index,
            max_bw_dl=entry.get("supportedBandwidthDL", entry.get("maxBandwidthDL", 0)),
            max_bw_ul=entry.get("supportedBandwidthUL", entry.get("maxBandwidthUL", 0)),
            max_scs=entry.get("supportedSubcarrierSpacingDL", entry.get("supportedSubcarrierSpacingUL", 0)),
            bw_90mhz_supported=entry.get("supportedBandwidthDL-90mhz", False),
        )
    except Exception:
        return None


def _normalize_nr_band(band_raw: dict) -> BandNrDetails | None:
    """Extract per-band NR details."""
    try:
        band_nr = band_raw.get("bandNR", band_raw.get("band", 0))

        mimo_dl = _parse_nr_mimo(band_raw.get("supportedMIMO-CapabilityDL", {}))
        mimo_ul = _parse_nr_mimo(band_raw.get("supportedMIMO-CapabilityUL", {}))
        mod_dl = _parse_nr_modulation(band_raw.get("supportedModulationDL", ""))
        mod_ul = _parse_nr_modulation(band_raw.get("supportedModulationUL", ""))

        # Bandwidths per SCS
        bandwidths = []
        for bws_raw in band_raw.get("channelBWs-DL", band_raw.get("channelBWs", [])):
            if isinstance(bws_raw, dict):
                scs = bws_raw.get("scs", 0)
                bws_dl = tuple(bws_raw.get("bwsDL", bws_raw.get("bw", ())))
                bws_ul = tuple(bws_raw.get("bwsUL", ()))
                bandwidths.append(BwsNr(scs=scs, bws_dl=bws_dl, bws_ul=bws_ul))

        return BandNrDetails(
            band=int(band_nr),
            mimo_dl=mimo_dl,
            mimo_ul=mimo_ul,
            modulation_dl=mod_dl,
            modulation_ul=mod_ul,
            max_uplink_duty_cycle=band_raw.get("maxUplinkDutyCycle", 0),
            power_class=band_raw.get("ue-PowerClass", 0),
            bandwidths=bandwidths,
            rate_matching_lte_crs=band_raw.get("rateMatchingLTE-CRS", False),
        )
    except Exception as e:
        logger.debug("Failed to normalize NR band: %s", e)
        return None


def _normalize_nr_combo(combo_raw: dict | list, feature_sets: FeatureSets) -> ComboNr | None:
    """Normalize a single NR band combination."""
    try:
        components = []
        band_list = combo_raw
        if isinstance(combo_raw, dict):
            band_list = combo_raw.get("bandList", combo_raw.get("supportedBandList", []))

        if not isinstance(band_list, list):
            return None

        for entry in band_list:
            comp = _extract_nr_component(entry, feature_sets)
            if comp:
                components.append(comp)

        if not components:
            return None

        return ComboNr(components=components)
    except Exception as e:
        logger.debug("Failed to normalize NR combo: %s", e)
        return None


def _extract_nr_component(entry: dict | list, feature_sets: FeatureSets) -> ComponentNr | None:
    """Extract a ComponentNr from a band combination entry."""
    if isinstance(entry, list):
        if len(entry) > 0:
            band = int(entry[0]) if isinstance(entry[0], (int, str)) else 0
            bw_dl = BwClass(entry[1]) if len(entry) > 1 else BwClass.NONE
            return ComponentNr(band=band, bw_class_dl=bw_dl)
        return None

    if isinstance(entry, dict):
        band = entry.get("bandNR", entry.get("band", 0))
        bw_dl = entry.get("bandwidthClassDL", entry.get("bwClassDL", ""))
        bw_ul = entry.get("bandwidthClassUL", entry.get("bwClassUL", ""))

        # Resolve feature set index if present
        max_bw_dl = 0
        max_scs = 0
        fs_idx = entry.get("featureSetCombination", entry.get("featureSet", 0))
        if fs_idx and fs_idx - 1 < len(feature_sets.feature_per_cc_dl):
            fcc = feature_sets.feature_per_cc_dl[fs_idx - 1]
            max_bw_dl = fcc.max_bw_dl
            max_scs = fcc.max_scs

        return ComponentNr(
            band=int(band),
            bw_class_dl=BwClass(bw_dl) if bw_dl else BwClass.NONE,
            bw_class_ul=BwClass(bw_ul) if bw_ul else BwClass.NONE,
            max_bw_dl=max_bw_dl,
            max_scs=max_scs,
        )

    return None


def _parse_nr_mimo(raw: dict | int) -> Mimo:
    """Parse NR MIMO capability."""
    if isinstance(raw, int):
        return Mimo(raw)
    if isinstance(raw, dict):
        for key in ("eightLayers", "fourLayers", "twoLayers", "oneLayer"):
            if key in raw:
                return {
                    "oneLayer": Mimo.ONE,
                    "twoLayers": Mimo.TWO,
                    "fourLayers": Mimo.FOUR,
                    "eightLayers": Mimo.EIGHT,
                }.get(key, Mimo.NONE)
    return Mimo.NONE


def _parse_nr_modulation(raw: str | dict) -> Modulation:
    """Parse NR modulation capability."""
    if isinstance(raw, str):
        mapping = {
            "qpsk": Modulation.QPSK,
            "16qam": Modulation.QAM16,
            "64qam": Modulation.QAM64,
            "256qam": Modulation.QAM256,
        }
        return mapping.get(raw.lower(), Modulation.NONE)
    return Modulation.NONE
