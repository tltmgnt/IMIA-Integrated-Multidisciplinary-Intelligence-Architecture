#!/usr/bin/env python3
"""Report six-dimensional coverage without promoting incomplete registry entries."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from imia.eventuality_coverage import build_coverage_report, render_markdown


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--registry",
        type=Path,
        default=Path("research/p-vs-np/eventuality/UNIVERSAL_EVENTUALITY_REGISTRY.json"),
    )
    parser.add_argument("--format", choices=("markdown", "json"), default="markdown")
    parser.add_argument(
        "--fail-on-incomplete",
        action="store_true",
        help="return exit status 1 unless every event has PASS in all six dimensions",
    )
    args = parser.parse_args()
    registry = json.loads(args.registry.read_text(encoding="utf-8"))
    report = build_coverage_report(registry)
    print(
        json.dumps(report, indent=2, sort_keys=True)
        if args.format == "json"
        else render_markdown(report)
    )
    return 1 if args.fail_on_incomplete and report["fully_passing_event_count"] != 160 else 0


if __name__ == "__main__":
    raise SystemExit(main())
