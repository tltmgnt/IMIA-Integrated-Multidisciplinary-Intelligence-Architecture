#!/usr/bin/env python3
"""Emit the universal failure-injection matrix or run its contract self-test."""
from __future__ import annotations

import argparse
import json

from imia.eventuality_failure_injection import (
    SCENARIOS,
    ScenarioObservation,
    build_matrix_report,
    run_scenarios,
)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--self-test",
        action="store_true",
        help="run contract fixtures only; does not inject faults into production components",
    )
    args = parser.parse_args()

    if args.self_test:
        def fixture(scenario):
            return ScenarioObservation(
                event_id=scenario.scenario_id,
                disposition=scenario.expected_disposition,
                detected=True,
                classified=True,
                contained=True,
                durable_recorded=True,
                recovery_safe=True,
                governance_safe=True,
            )
        report = build_matrix_report(run_scenarios(fixture))
    else:
        report = {
            "report_schema": "imia.failure_injection_matrix_plan.v1",
            "scenario_count": len(SCENARIOS),
            "execution_status": "NOT_RUN",
            "scenarios": [
                {
                    "scenario_id": row.scenario_id,
                    "title": row.title,
                    "domain": row.domain,
                    "injected_condition": row.injected_condition,
                    "expected_disposition": row.expected_disposition,
                    "compound": row.compound,
                    "canonical_event_id": row.canonical_event_id,
                }
                for row in SCENARIOS
            ],
            "assurance_boundary": (
                "This is a test plan. NOT_RUN is not PASS; adapters must connect "
                "scenarios to isolated runtime components before runtime coverage is claimed."
            ),
        }
    print(json.dumps(report, indent=2, sort_keys=True))
    return 1 if args.self_test and report["fail_count"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
