#!/usr/bin/env python3
"""Validate the versioned UEE eventuality matrix without promoting scenario status."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ALLOWED_DISPOSITIONS = {"ACCEPT", "REJECT", "REVALIDATE", "ESCALATE", "BLOCK"}
ALLOWED_SEVERITIES = {"S0", "S1", "S2", "S3", "S4"}
ALLOWED_STATUSES = {
    "SPECIFIED", "IMPLEMENTED", "TESTED", "INDEPENDENTLY_REPRODUCED", "ACCEPTED"
}
REQUIRED_FIELDS = {
    "id", "domain", "domain_label", "title", "trigger", "severity",
    "expected_disposition", "evidence_required", "acceptance_condition",
    "status", "evidence_refs",
}


def validate_matrix(matrix: dict) -> list[str]:
    errors: list[str] = []
    if matrix.get("schema_version") != "imia.uee.eventuality_matrix.v1":
        errors.append("unsupported or missing schema_version")
    scenarios = matrix.get("scenarios")
    if not isinstance(scenarios, list):
        return errors + ["scenarios must be a list"]
    if matrix.get("scenario_count") != len(scenarios):
        errors.append("scenario_count does not match scenarios length")
    ids: set[str] = set()
    for index, scenario in enumerate(scenarios):
        prefix = f"scenarios[{index}]"
        if not isinstance(scenario, dict):
            errors.append(f"{prefix} must be an object")
            continue
        missing = REQUIRED_FIELDS - scenario.keys()
        if missing:
            errors.append(f"{prefix} missing fields: {', '.join(sorted(missing))}")
            continue
        scenario_id = scenario["id"]
        if not isinstance(scenario_id, str) or not scenario_id:
            errors.append(f"{prefix}.id must be a non-empty string")
        elif scenario_id in ids:
            errors.append(f"duplicate scenario id: {scenario_id}")
        else:
            ids.add(scenario_id)
        if scenario["severity"] not in ALLOWED_SEVERITIES:
            errors.append(f"{prefix}.severity is invalid")
        if scenario["expected_disposition"] not in ALLOWED_DISPOSITIONS:
            errors.append(f"{prefix}.expected_disposition is invalid")
        if scenario["status"] not in ALLOWED_STATUSES:
            errors.append(f"{prefix}.status is invalid")
        if not isinstance(scenario["evidence_required"], list) or not scenario["evidence_required"]:
            errors.append(f"{prefix}.evidence_required must be a non-empty list")
        if not isinstance(scenario["evidence_refs"], list):
            errors.append(f"{prefix}.evidence_refs must be a list")
        if scenario["status"] != "SPECIFIED" and not scenario["evidence_refs"]:
            errors.append(f"{prefix} cannot advance status without evidence_refs")
    domain_ids = {
        scenario_id
        for domain in matrix.get("domains", [])
        for scenario_id in domain.get("scenario_ids", [])
    }
    if domain_ids != ids:
        errors.append("domain scenario_ids must cover each scenario exactly by ID")
    return errors


def main() -> int:
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(
        "docs/UEE_EVENTUALITY_MATRIX_V1.json"
    )
    try:
        matrix = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"matrix load failed: {exc}", file=sys.stderr)
        return 2
    errors = validate_matrix(matrix)
    if errors:
        print("\n".join(f"ERROR: {error}" for error in errors), file=sys.stderr)
        return 1
    print(f"VALID: {len(matrix['scenarios'])} scenarios; catalogue only, no scenario promoted")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
