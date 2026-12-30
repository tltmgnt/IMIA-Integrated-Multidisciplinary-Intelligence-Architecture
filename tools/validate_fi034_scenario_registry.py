#!/usr/bin/env python3
"""Validate FI-034 scenario registry structure and evidence integrity.

Candidate file mappings are deliberately not treated as verified test coverage.
PASS requires structured, revision-bound evidence references.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
REGISTRY = ROOT / "docs" / "FI034_AGENTIC_SCENARIO_REGISTRY.json"
EXPECTED = {f"FI-S{i:02d}" for i in range(1, 49)}
VALID_COVERAGE = {"CANDIDATE_FILE_MAPPING", "UNMAPPED"}
VALID_EXECUTION = {"NOT_RUN", "PASS", "FAIL", "INCONCLUSIVE", "BLOCKED"}
VALID_DISPOSITIONS = {"ACCEPT", "REJECT", "REVALIDATE", "ESCALATE", "BLOCK"}
EVIDENCE_FIELDS = {
    "source_sha",
    "workflow_run_id",
    "job_id",
    "artifact_digest",
    "uri",
}


def _valid_evidence_ref(ref: Any) -> bool:
    """Require a complete, revision-bound evidence locator, not a bare string."""
    if not isinstance(ref, dict) or not EVIDENCE_FIELDS.issubset(ref):
        return False
    if not all(
        isinstance(ref.get(key), str) and ref[key].strip()
        for key in ("source_sha", "artifact_digest", "uri")
    ):
        return False
    if not all(
        isinstance(ref.get(key), (str, int)) and str(ref[key]).strip()
        for key in ("workflow_run_id", "job_id")
    ):
        return False
    return len(ref["source_sha"]) == 40 and len(ref["artifact_digest"]) >= 32


def validate(data: dict, root: Path = ROOT) -> list[str]:
    errors: list[str] = []
    if not isinstance(data, dict):
        return ["registry root must be an object"]
    if data.get("schema_version") != "imia.fi034_scenario_registry.v1":
        errors.append("unsupported schema_version")
    policy = data.get("policy")
    if not isinstance(policy, dict):
        errors.append("policy must be an object")
        policy = {}
    if policy.get("unknown_never_pass") is not True:
        errors.append("unknown_never_pass must be true")
    if policy.get("scenario_specification_is_not_execution") is not True:
        errors.append("scenario specification must not imply execution")
    if policy.get("coverage_requires_test_level_review") is not True:
        errors.append("coverage_requires_test_level_review must be true")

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

    resolved_root = root.resolve()
    for row in rows:
        if not isinstance(row, dict):
            continue
        sid = row.get("id", "<missing>")
        if row.get("coverage_status") not in VALID_COVERAGE:
            errors.append(f"{sid}: invalid coverage_status")
        if row.get("execution_status") not in VALID_EXECUTION:
            errors.append(f"{sid}: invalid execution_status")
        if row.get("expected_disposition") not in VALID_DISPOSITIONS:
            errors.append(f"{sid}: invalid expected_disposition")

        refs = row.get("evidence_refs")
        if not isinstance(refs, list):
            errors.append(f"{sid}: evidence_refs must be an array")
            refs = []
        if row.get("execution_status") == "PASS":
            if not refs:
                errors.append(f"{sid}: PASS requires evidence_refs")
            elif not all(_valid_evidence_ref(ref) for ref in refs):
                errors.append(f"{sid}: PASS requires complete revision-bound evidence references")
        elif refs and not all(_valid_evidence_ref(ref) for ref in refs):
            errors.append(f"{sid}: malformed evidence reference")

        mapping = row.get("mapping")
        if not isinstance(mapping, dict):
            errors.append(f"{sid}: mapping must be an object")
            continue
        if row.get("coverage_status") == "CANDIDATE_FILE_MAPPING":
            rel = mapping.get("path")
            if not isinstance(rel, str) or not rel.strip():
                errors.append(f"{sid}: candidate mapping requires path")
            else:
                path = (resolved_root / rel).resolve()
                try:
                    path.relative_to(resolved_root)
                except ValueError:
                    errors.append(f"{sid}: candidate mapping path escapes repository")
                else:
                    if not path.exists():
                        errors.append(f"{sid}: candidate mapping path missing")
        else:
            # Preserve descriptive mapping kinds (workflow, reproduction, etc.).
            # They remain UNMAPPED until a real test-level mapping is established.
            if not isinstance(mapping.get("reason"), str) or not mapping["reason"].strip():
                errors.append(f"{sid}: unmapped scenario requires a reason")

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
    print(
        f"PASS: {len(data['scenarios'])} unique scenario records; "
        f"{mapped} candidate mappings; {unmapped} unmapped; "
        "no execution or coverage overclaim."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
