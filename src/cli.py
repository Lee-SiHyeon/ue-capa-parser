# pyright: reportUnusedCallResult=false, reportAny=false
"""CLI entry point for UE Capability Parser."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from src.models.capabilities import Capabilities, MultiCapabilities
from src.models.enums import LogType

# Ensure project root is on sys.path
_PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

_BINARY_EXTENSIONS = {".hdf", ".bin", ".dlf", ".qmdl", ".sdm"}


def _read_input(input_path: str | None) -> str | bytes:
    """Read text inputs as str and binary capture files as bytes."""
    if input_path == "-" or input_path is None:
        if sys.stdin.isatty():
            print("Reading from stdin. Paste input and press Ctrl+D (or Ctrl+Z on Windows):")
        return sys.stdin.read()

    path = Path(input_path)
    if not path.exists():
        raise FileNotFoundError(f"file not found: {path}")

    if path.suffix.lower() in _BINARY_EXTENSIONS:
        return path.read_bytes()
    return path.read_text(encoding="utf-8", errors="replace")


def _parse_by_cli_type(raw: str | bytes, input_type: str, filename: str):
    """Dispatch CLI type selections to the appropriate importer path."""
    from src.importers import auto_detect_and_parse, parse_qxdm_input, parse_with_type

    if input_type == "auto":
        return auto_detect_and_parse(raw, filename=filename)
    if input_type == "qxdm":
        return parse_qxdm_input(raw, filename=filename)

    type_map = {
        "hex": LogType.H,
        "0xb0cd": LogType.QLTE,
        "0xb826": LogType.QNR,
        "wireshark": LogType.W,
        "qcat": LogType.QC,
        "tems": LogType.T,
        "amarisoft": LogType.A,
        "nsg": LogType.N,
        "osix": LogType.O,
    }
    return parse_with_type(type_map[input_type], raw, filename=filename)


def _primary_capability(result: Capabilities | MultiCapabilities) -> Capabilities:
    """Return the first capability object from parse results."""
    if isinstance(result, MultiCapabilities):
        return result.capabilities_list[0]
    return result


def main():
    parser = argparse.ArgumentParser(
        prog="uecap",
        description="UE Capability Parser - decode UE capability from QXDM logs, Wireshark, hex dumps, and more",
    )
    parser.add_argument(
        "input",
        nargs="?",
        help="Input file path or '-' for stdin",
    )
    parser.add_argument(
        "-t", "--type",
        choices=["auto", "hex", "qxdm", "0xb0cd", "0xb826", "wireshark", "qcat", "tems", "amarisoft", "nsg", "osix"],
        default="auto",
        help="Input log type (default: auto-detect)",
    )
    parser.add_argument(
        "-f", "--format",
        choices=["terminal", "json", "csv"],
        default="terminal",
        help="Output format (default: terminal)",
    )
    parser.add_argument(
        "-o", "--output",
        help="Output file path (default: stdout)",
    )
    parser.add_argument(
        "--sort-by-band",
        action="store_true",
        default=True,
        help="Sort combos by band number (default: True)",
    )
    parser.add_argument(
        "--filter-cc",
        type=int,
        help="Filter by component carrier count (1-6)",
    )
    parser.add_argument(
        "--filter-band",
        type=int,
        help="Filter by specific band number",
    )
    parser.add_argument(
        "--filter-uplink",
        action="store_true",
        help="Show only UL CA combos",
    )
    parser.add_argument(
        "--filter-type",
        choices=["LTE-CA", "NR-CA", "EN-DC", "NR-DC"],
        help="Filter by combo type",
    )
    parser.add_argument(
        "-v", "--verbose",
        action="store_true",
        help="Show detailed component info",
    )

    args = parser.parse_args()

    # Import and parse
    from src.filters.combo_filter import ComboFilter
    from src.renderers.terminal import render_terminal
    from src.renderers.json_renderer import to_json
    from src.renderers.csv_renderer import combos_to_csv

    try:
        raw = _read_input(args.input)
        result = _parse_by_cli_type(raw, args.type, args.input or "")
    except FileNotFoundError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)

    cap = _primary_capability(result)

    # Apply filters
    cf = ComboFilter(cap)
    filtered = cf.apply(
        sort_by_band=args.sort_by_band,
        filter_cc=args.filter_cc,
        filter_band=args.filter_band,
        filter_uplink_only=args.filter_uplink,
        filter_type=args.filter_type,
    )

    # Render output
    if args.format == "json":
        output = to_json(cap)
    elif args.format == "csv":
        output = combos_to_csv(cap)
    else:
        output = render_terminal(cap, verbose=args.verbose)
        if filtered and (args.filter_cc or args.filter_band or args.filter_uplink or args.filter_type):
            output += f"\n--- Filtered: {len(filtered)} combos ---\n"
            for label, combo in filtered:
                output += f"  {combo.to_compact_str()} ({label})\n"

    # Write output
    if args.output:
        Path(args.output).write_text(output, encoding="utf-8")
        print(f"Output written to {args.output}")
    else:
        print(output)


if __name__ == "__main__":
    main()
