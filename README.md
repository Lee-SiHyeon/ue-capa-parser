# UE Capability Parser

Python parser for decoding UE capability information from QXDM logs, Wireshark traces, hex dumps, and more. Combines the features of [sqimway.com/ue_capa.php](https://www.sqimway.com/ue_capa.php) and [uecapability.smartphonecombo.it/parser](https://uecapability.smartphonecombo.it/parser/) into a single tool.

## Features

### Input Formats

| Format | Description |
|--------|-------------|
| Hex dump | Raw UPER hex of UE-EUTRA/NR/MRDC-Capability |
| Multi-section hex | Separate `[EUTRA]`/`[NR]`/`[MRDC]` sections |
| QXDM 0xB0CD | LTE RRC Supported CA Combos (binary & hexdump) |
| QXDM 0xB826 | NR5G RRC Supported CA Combos (binary & hexdump) |
| QCAT | QCAT decoded UE Capability Information |
| Wireshark | Wireshark RRC dissector output |
| TEMS | TEMS UE Capability Information |
| Amarisoft | Amarisoft UE Capability Information |
| NSG | Qtrun NSG/Airscreen UE Capability |
| Osix | Osix UE Capability Information |
| MediaTek CA_COMB_INFO | MediaTek LTE CA trace |
| MediaTek NR Trace | MediaTek NR trace log |
| Shannon | Shannon LTE/NR UE Cap Config (protobuf) |
| PCAP / QMDL / DLF / HDF / SDM | Baseband log formats |
| Qualcomm NV Item 28874 | Binary NV item |
| Qualcomm Carrier Policy | LTE carrier policy text |
| Qualcomm NR Cap Prune | NR capability pruning text |

### Decoded Fields

- **Band Combinations**: LTE CA, NR CA, EN-DC, NR-DC with bandwidth class, MIMO, modulation
- **Per-Band Details**: MIMO DL/UL layers, modulation DL/UL, power class, bandwidth per SCS
- **NR Specific**: 90 MHz BW, max SCS, max BW DL/UL, UL TX switch, rate matching LTE-CRS
- **Feature Sets**: Per-CC feature resolution with indexed lookup
- **BCS**: Bandwidth Combination Sets (empty, single, multi, all)
- **LTE Category**: DL/UL category numbers
- **RAT Capabilities**: Release, segmentation support, UE type (eMBB/RedCap)
- **Metadata**: Log type, parser version, timestamp

### Filtering & Sorting (sqimway-style)

- Sort by band number
- Filter by CC count (1CC ~ 6CC+)
- Filter by specific band (B1 ~ B70+)
- Filter UL CA only
- Filter by combo type (LTE-CA, NR-CA, EN-DC, NR-DC)

### Output Formats

- **Terminal**: Human-readable report with bit-level explanations
- **JSON**: Machine-readable, compatible with smartphonecombo.it schema
- **CSV**: Spreadsheet-friendly combo export

## Installation

```bash
pip install pycrate
git clone https://github.com/Lee-SiHyeon/ue-capa-parser.git
cd ue-capa-parser
```

## Usage

### CLI

```bash
# Auto-detect format, terminal output
python -m src.cli input.txt

# Specific format
python -m src.cli input.hex -t hex

# QXDM 0xB0CD log
python -m src.cli qxdm_log.bin -t 0xb0cd

# JSON output
python -m src.cli input.txt -f json -o output.json

# CSV output
python -m src.cli input.txt -f csv -o combos.csv

# Filter: 2CC combos containing band 78
python -m src.cli input.txt --filter-cc 2 --filter-band 78

# Filter: UL CA only, NR-CA type
python -m src.cli input.txt --filter-uplink --filter-type NR-CA

# Verbose mode (per-component details)
python -m src.cli input.txt -v
```

### Python API

```python
from src.importers import auto_detect_and_parse
from src.filters.combo_filter import ComboFilter
from src.renderers.terminal import render_terminal
from src.renderers.json_renderer import to_json

# Parse from file
with open("input.txt") as f:
    raw = f.read()
result = auto_detect_and_parse(raw)

cap = result.capabilities_list[0] if hasattr(result, 'capabilities_list') else result

# Filter
cf = ComboFilter(cap)
filtered = cf.apply(filter_band=78, filter_cc=2)

# Render
print(render_terminal(cap))
print(to_json(cap))
```

### Advanced: ASN.1 Decoding

```python
from src.decoders.asn1_pycrate import decode_eutra_capability, decode_nr_capability, decode_mrdc_capability

# Decode raw UPER hex
eutra_dict = decode_eutra_capability("0f8324...")
nr_dict = decode_nr_capability("3821a0...")
mrdc_dict = decode_mrdc_capability("2c1088...")

# Normalize to Capabilities model
from src.decoders.eutra import normalize_eutra
from src.decoders.nr import normalize_nr
from src.decoders.mrdc import normalize_mrdc

cap_eutra = normalize_eutra(eutra_dict)
cap_nr = normalize_nr(nr_dict)
cap_mrdc = normalize_mrdc(mrdc_dict)
```

## Project Structure

```
ue-capa-parser/
├── asn1/definition/           # 3GPP ASN.1 schemas (NR-RRC, EUTRA-RRC, NGAP, S1AP)
│   ├── nr-rrc/                # NR-RRC-Definitions.asn (1.6MB)
│   ├── lte-rrc/               # EUTRA-RRC-Definitions.asn (672KB)
│   ├── ngap/                  # NGAP ASN.1
│   ├── s1ap/                  # S1AP ASN.1
│   ├── ShannonLteUeCap.proto
│   └── ShannonNrUeCap.proto
├── src/
│   ├── cli.py                 # CLI entry point
│   ├── models/                # Data models
│   │   ├── capabilities.py    # Main Capabilities & MultiCapabilities
│   │   ├── combo.py            # ComboLte, ComboNr, ComboEnDc, ComboNrDc
│   │   ├── component.py        # ComponentLte, ComponentNr
│   │   ├── band.py             # BandLteDetails, BandNrDetails, BandBoxed
│   │   ├── feature.py          # FeatureSet, FeatureSets, FeaturePerCC
│   │   ├── bcs.py              # Bandwidth Combination Sets
│   │   ├── enums.py            # BwClass, Mimo, Modulation, Rat, LogType
│   │   ├── bandwidth.py         # BandwidthLte, BwsNr
│   │   ├── filter.py           # UE capability filter models
│   │   ├── rat_capabilities.py # RAT-level metadata
│   │   └── uplink_tx_switch.py # UL TX switch config
│   ├── importers/              # Input format handlers
│   │   ├── __init__.py         # BaseImporter, registry, auto-detect
│   │   ├── qxdm.py             # QXDM 0xB0CD/0xB826 parser
│   │   ├── hexdump.py          # Raw hex dump importer
│   │   └── capability_info.py  # Wireshark/QCAT/TEMS/Amarisoft/NSG/Osix
│   ├── decoders/               # ASN.1 decoding & normalization
│   │   ├── asn1_pycrate.py     # pycrate UPER decoder wrapper
│   │   ├── eutra.py            # UE-EUTRA-Capability normalization
│   │   ├── nr.py               # UE-NR-Capability normalization
│   │   └── mrdc.py             # UE-MRDC-Capability normalization
│   ├── filters/                # sqimway-style filtering
│   │   └── combo_filter.py     # Band, CC count, UL, type filtering
│   ├── renderers/              # Output formatters
│   │   ├── terminal.py         # Human-readable terminal output
│   │   ├── json_renderer.py    # JSON output
│   │   └── csv_renderer.py     # CSV export
│   ├── api/                    # REST API stub
│   └── exporters/              # Export stub
├── tests/
├── samples/
└── pyproject.toml
```

## 3GPP References

- **TS 36.331**: LTE RRC protocol, UE-EUTRA-Capability IE definition
- **TS 38.331**: NR RRC protocol, UE-NR-Capability and UE-MRDC-Capability IE definitions
- **TS 38.306**: UE radio access capability parameters

## License

This project includes 3GPP ASN.1 definition files sourced from the [uecapabilityparser](https://github.com/HandyMenny/uecapabilityparser) project.