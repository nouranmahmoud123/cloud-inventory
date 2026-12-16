"""Command line interface."""

from __future__ import annotations

import argparse
import os
import sys
from typing import List, Optional

from . import __version__
from .analyzer import build_report
from .errors import InventoryError
from .loader import load_servers_from_aws, load_servers_from_json
from .reporters import FORMATS, write_reports


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="cloud-inventory",
        description="Check a cloud server inventory, estimate the monthly cost "
        "and write a report.",
    )
    p.add_argument("input", nargs="?", default="servers.json",
                   help="input JSON file (default: servers.json)")
    p.add_argument("--source", choices=["json", "aws"], default="json",
                   help="read from a JSON file or from a live AWS account")
    p.add_argument("--region", help="AWS region (only with --source aws)")
    p.add_argument("-f", "--format", nargs="+", choices=FORMATS, default=["json"],
                   help="report formats to write (json is always written)")
    p.add_argument("-o", "--output-dir",
                   help="output folder (default: $OUTPUT_DIR or current folder)")
    p.add_argument("--stop-untagged", action="store_true",
                   help="simulate stopping servers without an env tag and show "
                   "the new cost (nothing is changed in AWS)")
    p.add_argument("--fail-on-warnings", action="store_true",
                   help="exit with code 2 if there are warnings (useful in CI)")
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return p


def print_summary(report: dict, paths: List[str]) -> None:
    print(f"Servers: {report['total_servers']}  States: {report['by_state']}")
    print(f"Estimated monthly cost: ${report['monthly_cost']:.2f}")
    for w in report["warnings"]:
        print(f"Warning ({w['type']}): {w['server']}")

    if "stop_untagged" in report:
        s = report["stop_untagged"]
        print(f"Stopped untagged servers: {', '.join(s['stopped']) or 'none'}")
        print(f"New monthly cost: ${s['new_monthly_cost']:.2f} (saved ${s['saved']:.2f})")

    for path in paths:
        print(f"Report written to {path}")


def main(argv: Optional[List[str]] = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.source == "aws":
            servers = load_servers_from_aws(args.region)
        else:
            servers = load_servers_from_json(args.input)

        report = build_report(servers, stop_untagged=args.stop_untagged)
        output_dir = args.output_dir or os.environ.get("OUTPUT_DIR", ".")
        paths = write_reports(report, output_dir, args.format)
    except InventoryError as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1

    print_summary(report, paths)
    if args.fail_on_warnings and report["warnings"]:
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
