#!/usr/bin/env python3
"""Validate FI-034 scenario registry integrity and candidate file mappings."""
from __future__ import annotations
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REGISTRY = ROOT / "docs" / "FI034_AGENTIC_SCENARIO_REGISTRY.json"
EXPECTED = {f"FI-S{i:02d}" for i in range(1, 49)}
VALID_COVERAGE = {"CANDIDATE_FILE_MAPPING", "UNMAPPED"}
VALID_EXECUTION = {"NOT_RUN", "PASS", "FAIL", "INCONCLUSIVE", "BLOCKED"}

def validate(data: dict, root: Path = ROOT) -> list[str]:
    errors: list[str] = []
    if data.get("schema_version") != "imia.fi034_scenario_registry.v1":
        errors.append("unsupported schema_version")
    policy = data.get("policy", {})
    if policy.get("unknown_never_pass") is not True:
        errors.append("unknown_never_pass must be true")
    if policy.get("scenario_specification_is_not_execution") is not True:
        errors.append("scenario specification must not imply execution")
    rows = data.get("scenarios")
    if not isinstance(rows, list):
        return errors + ["scenarios must be an array"]
    ids = [row.get("id") for row in rows if isinstance(row, dict)]
    if len(ids) != len(rows):
        errors.append("every scenario must be an object")
    if len(ids) != len(set(ids)):
        errors.append("duplicate scenario IDs")
    if set(ids) != EXPECTED:
        errors.append("scenario IDs must be exactly FI-S01 through FI-S48")
    for row in rows:
        sid = row.get("id", "<missing>")
        if row.get("coverage_status") not in VALID_COVERAGE:
            errors.append(f"{sid}: invalid coverage_status")
        if row.get("execution_status") not in VALID_EXECUTION:
            errors.append(f"{sid}: invalid execution_status")
        if row.get("execution_status") == "PASS" and not row.get("evidence_refs"):
            errors.append(f"{sid}: PASS requires evidence_refs")
        mapping = row.get("mapping", {})
        if row.get("coverage_status") == "CANDIDATE_FILE_MAPPING":
            rel = mapping.get("path")
            if not isinstance(rel, str) or not rel:
                errors.append(f"{sid}: candidate mapping requires path")
            else:
                path = (root / rel).resolve()
                if not path.is_relative_to(root.resolve()) or not path.exists():
                    errors.append(f"{sid}: candidate mapping path missing or escapes repository")
        elif mapping.get("kind") != "unmapped":
            errors.append(f"{sid}: unmapped scenario must declare kind=unmapped")
    return errors

def main() -> int:
    try:
        data = json.loads(REGISTRY.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"FAIL: cannot load registry: {exc}", file=sys.stderr)
        return 1
    errors = validate(data)
    if errors:
        print("\n".join(f"FAIL: {item}" for item in errors), file=sys.stderr)
        return 1
    mapped = sum(row["coverage_status"] == "CANDIDATE_FILE_MAPPING" for row in data["scenarios"])
    unmapped = len(data["scenarios"]) - mapped
    print(f"PASS: {len(data['scenarios'])} unique scenario records; {mapped} candidate file mappings; {unmapped} explicitly unmapped; none claimed executed.")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
