"""End-to-end REMETHEON report -> IMIA intake -> formalization-plan pipeline.

This is a deterministic data-contract pipeline. It does not invoke an AI model,
write a proof registry, generate Lean code, or run a theorem prover.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from imia.remetheon_bridge import ingest_report
from imia.remetheon_formalization import build_formalization_plan

MAX_REPORT_BYTES = 2_000_000


def process_report(report: Any) -> dict[str, Any]:
    """Validate a candidate report and produce an auditable task plan."""
    intake = ingest_report(report)
    plan = build_formalization_plan(intake)
    return {
        "schema": "imia.remetheon.pipeline.v1",
        "status": "PLANNING_ONLY",
        "report_provider": report.get("provider") if type(report) is dict else None,
        "ai_generated": report.get("ai_generated") if type(report) is dict else None,
        "intake": intake,
        "formalization_plan": plan,
        "execution": {
            "model_invoked": False,
            "lean_source_generated": False,
            "kernel_check_performed": False,
            "proof_registry_mutated": False,
            "claim_promoted": False,
            "millennium_problem_solved": False,
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path, help="REMETHEON report JSON")
    parser.add_argument("--output", type=Path, help="write pipeline JSON")
    args = parser.parse_args()
    if args.report.stat().st_size > MAX_REPORT_BYTES:
        raise SystemExit("REMETHEON report exceeds maximum permitted size")
    report = json.loads(args.report.read_text(encoding="utf-8"))
    result = process_report(report)
    rendered = json.dumps(result, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered, encoding="utf-8")
    else:
        print(rendered)


if __name__ == "__main__":
    main()
