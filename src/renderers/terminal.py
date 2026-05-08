"""Terminal human-readable renderer for Capabilities.

Produces a detailed, formatted output showing all UE capability fields
with bit-level explanations and human-readable value descriptions.
"""
from __future__ import annotations

from src.models.band import BandLteDetails, BandNrDetails
from src.models.bcs import EmptyBCS
from src.models.capabilities import Capabilities
from src.models.combo import ComboEnDc, ComboLte, ComboNr, ComboNrDc
from src.models.component import ComponentLte, ComponentNr
from src.models.enums import BwClass, Mimo, Modulation


def _section(title: str) -> str:
    return f"\n{'=' * 60}\n  {title}\n{'=' * 60}"


def _subsection(title: str) -> str:
    return f"\n--- {title} ---"


def _mimo_str(val: Mimo) -> str:
    if val == Mimo.NONE:
        return "-"
    return f"{val.value} layers"


def _mod_str(val: Modulation) -> str:
    if val == Modulation.NONE:
        return "-"
    return val.value


def _bw_class_str(val: BwClass) -> str:
    if val == BwClass.NONE:
        return "-"
    return val.value


def _component_detail(comp: ComponentLte | ComponentNr, prefix: str = "") -> list[str]:
    """Generate human-readable component details."""
    lines = [f"{prefix}{comp.to_compact_str()}"]
    prefix2 = prefix + "  "
    lines.append(f"{prefix2}DL BW class: {_bw_class_str(comp.bw_class_dl)}")
    lines.append(f"{prefix2}UL BW class: {_bw_class_str(comp.bw_class_ul)}")
    lines.append(f"{prefix2}DL MIMO:     {_mimo_str(comp.mimo_dl)}")
    lines.append(f"{prefix2}UL MIMO:     {_mimo_str(comp.mimo_ul)}")
    lines.append(f"{prefix2}DL Mod:      {_mod_str(comp.modulation_dl)}")
    lines.append(f"{prefix2}UL Mod:      {_mod_str(comp.modulation_ul)}")

    if isinstance(comp, ComponentNr):
        lines.append(f"{prefix2}FR2:        {'Yes' if comp.is_fr2 else 'No'}")
        if comp.max_scs:
            lines.append(f"{prefix2}Max SCS:    {comp.max_scs} kHz")
        if comp.max_bw_dl:
            lines.append(f"{prefix2}Max BW DL:  {comp.max_bw_dl} MHz")
        if comp.max_bw_ul:
            lines.append(f"{prefix2}Max BW UL:  {comp.max_bw_ul} MHz")
        if comp.bw_90mhz_supported:
            lines.append(f"{prefix2}90 MHz BW:  Supported")
        if comp.ul_tx_switch:
            lines.append(f"{prefix2}UL TX Sw:   Supported")

    return lines


def render_terminal(cap: Capabilities, verbose: bool = False) -> str:
    """Render Capabilities as a detailed human-readable terminal output."""
    lines: list[str] = []

    # Header
    lines.append(_section("UE Capability Report"))
    if cap.metadata:
        for k, v in cap.metadata.items():
            if k.startswith("raw_") and not verbose:
                continue
            lines.append(f"  {k}: {v}")

    # RAT capabilities
    if cap.rat_capabilities:
        lines.append(_subsection("RAT Capabilities"))
        for rat_cap in cap.rat_capabilities:
            rat_name = rat_cap.rat.value
            lines.append(f"  {rat_name}: Release {rat_cap.release or '?'}")
            if rat_cap.ue_cap_segmentation_supported is not None:
                lines.append(f"    Segmentation: {'Yes' if rat_cap.ue_cap_segmentation_supported else 'No'}")
            if hasattr(rat_cap, "ue_type"):
                lines.append(f"    UE Type: {rat_cap.ue_type.value}")

    # LTE Category
    if cap.lte_category_dl or cap.lte_category_ul:
        lines.append(_subsection("LTE Category"))
        lines.append(f"  DL: Cat {cap.lte_category_dl}")
        lines.append(f"  UL: Cat {cap.lte_category_ul}")

    # LTE Bands
    if cap.lte_bands:
        lines.append(_subsection("LTE Band Details"))
        for band in cap.lte_bands:
            lines.append(f"  B{band.band}:")
            lines.append(f"    DL MIMO: {_mimo_str(band.mimo_dl)}  UL MIMO: {_mimo_str(band.mimo_ul)}")
            lines.append(f"    DL Mod:  {_mod_str(band.modulation_dl)}  UL Mod:  {_mod_str(band.modulation_ul)}")
            if band.power_class:
                lines.append(f"    Power class: {band.power_class}")

    # NR Bands
    if cap.nr_bands:
        lines.append(_subsection("NR Band Details"))
        for band in cap.nr_bands:
            fr = "FR2" if band.is_fr2 else "FR1"
            lines.append(f"  n{band.band} ({fr}):")
            lines.append(f"    DL MIMO: {_mimo_str(band.mimo_dl)}  UL MIMO: {_mimo_str(band.mimo_ul)}")
            lines.append(f"    DL Mod:  {_mod_str(band.modulation_dl)}  UL Mod:  {_mod_str(band.modulation_ul)}")
            if band.power_class:
                lines.append(f"    Power class: {band.power_class}")
            if band.max_uplink_duty_cycle:
                lines.append(f"    Max UL duty cycle: {band.max_uplink_duty_cycle}%")
            if band.rate_matching_lte_crs:
                lines.append(f"    Rate matching LTE-CRS: Supported")
            if band.bandwidths:
                lines.append(f"    BW: {band.bws_to_string()}")
            if band.bw_90mhz_supported():
                lines.append(f"    90 MHz BW: Supported")

    # NR NSA/SA bands (from EUTRA container)
    if cap.nr_nsa_bands:
        bands_str = ", ".join(f"n{b.band}" for b in cap.nr_nsa_bands)
        lines.append(_subsection("NR NSA Bands (from EUTRA container)"))
        lines.append(f"  {bands_str}")
    if cap.nr_sa_bands:
        bands_str = ", ".join(f"n{b.band}" for b in cap.nr_sa_bands)
        lines.append(_subsection("NR SA Bands (from EUTRA container)"))
        lines.append(f"  {bands_str}")

    # Combos
    combo_sections = [
        ("LTE CA Combos", cap.lte_combos),
        ("NR CA Combos", cap.nr_combos),
        ("EN-DC Combos", cap.endc_combos),
        ("NR-DC Combos", cap.nrdc_combos),
    ]
    for title, combos in combo_sections:
        if not combos:
            continue
        lines.append(_subsection(f"{title} ({len(combos)} total)"))
        for i, combo in enumerate(combos, 1):
            bcs_str = combo.bcs().to_compact_str()
            bcs_suffix = f" [{bcs_str}]" if bcs_str else ""
            lines.append(f"  {i:3d}. {combo.to_compact_str()}{bcs_suffix}")
            if verbose:
                for comp in combo.master_components():
                    lines.extend(_component_detail(comp, "      "))

    # Summary
    lines.append(_section("Summary"))
    lines.append(f"  LTE CA combos:  {len(cap.lte_combos)}")
    lines.append(f"  NR CA combos:   {len(cap.nr_combos)}")
    lines.append(f"  EN-DC combos:   {len(cap.endc_combos)}")
    lines.append(f"  NR-DC combos:   {len(cap.nrdc_combos)}")
    lines.append(f"  LTE bands:      {len(cap.lte_bands)}")
    lines.append(f"  NR bands:       {len(cap.nr_bands)}")
    lines.append("")

    return "\n".join(lines)
