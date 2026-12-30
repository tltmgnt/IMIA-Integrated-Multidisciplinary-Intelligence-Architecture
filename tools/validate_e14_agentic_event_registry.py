#!/usr/bin/env python3
"""Validate the PR #1177 E14 eventuality registry without implying execution."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
REGISTRY = ROOT / "docs" / "E14_AGENTIC_EVENTUALITY_REGISTRY.json"
EXPECTED_IDS = {f"INV-{number:03d}" for number in range(1, 25)}
SEVERITIES = {"HIGH", "BLOCKING"}
DISPOSITIONS = {"ACCEPT", "REJECT", "REVALIDATE", "ESCALATE", "BLOCK"}
IMPLEMENTATION = {"SPECIFIED_NOT_IMPLEMENTED", "IMPLEMENTED", "PARTIALLY_IMPLEMENTED"}
EXECUTION = {"NOT_RUN", "PASS", "FAIL", "INCONCLUSIVE", "BLOCKED"}
REQUIRED = {
    "id", "title", "severity", "trigger", "handler", "expected_result",
    "recovery", "expected_tect_x", "implementation_status",
    "execution_status", "test_mapping", "evidence_requirements", "evidence_refs",
}
SHA_RE = re.compile(r"^[0-9a-f]{40}$")


def validate(data: Any, root: Path = ROOT) -> list[str]:
    errors: list[str] = []
    if not isinstance(data, dict):
        return ["registry root must be an object"]
    if data.get("schema_version") != "imia.e14.agentic_event_registry.v1":
        errors.append("unsupported schema_version")
    policy = data.get("policy")
    if not isinstance(policy, dict):
        errors.append("policy must be an object")
        policy = {}
    for key in (
        "unknown_never_pass", "specification_is_not_execution",
        "implementation_status_must_be_explicit", "evidence_must_bind_exact_head",
        "stale_evidence_invalidates_dependents", "human_approval_required_for_acceptance",
    ):
        if policy.get(key) is not True:
            errors.append(f"policy.{key} must be true")

    rows = data.get("scenarios")
    if not isinstance(rows, list):
        return errors + ["scenarios must be an array"]
    ids: list[str] = []
    for index, row in enumerate(rows):
        if not isinstance(row, dict):
            errors.append(f"scenario[{index}] must be an object")
            continue
        missing = REQUIRED - row.keys()
        if missing:
            errors.append(f"scenario[{index}] missing fields: {', '.join(sorted(missing))}")
            continue
        sid = row["id"]
        if not isinstance(sid, str) or not sid:
            errors.append(f"scenario[{index}] has invalid id")
        else:
            ids.append(sid)
        for key in ("title", "trigger", "handler", "expected_result", "recovery"):
            if not isinstance(row[key], str) or not row[key].strip():
                errors.append(f"{sid}: {key} must be non-empty text")
        if row["severity"] not in SEVERITIES:
            errors.append(f"{sid}: invalid severity")
        if row["expected_tect_x"] not in DISPOSITIONS:
            errors.append(f"{sid}: invalid TECT-X disposition")
        if row["implementation_status"] not in IMPLEMENTATION:
            errors.append(f"{sid}: invalid implementation_status")
        if row["execution_status"] not in EXECUTION:
            errors.append(f"{sid}: invalid execution_status")
        mapping = row["test_mapping"]
        if not isinstance(mapping, dict) or not isinstance(mapping.get("path"), str) or not isinstance(mapping.get("test"), str):
            errors.append(f"{sid}: test_mapping requires path and test")
        else:
            repo = root.resolve()
            candidate = (repo / mapping["path"]).resolve()
            try:
                candidate.relative_to(repo)
            except ValueError:
                errors.append(f"{sid}: test path escapes repository")
            else:
                if not candidate.is_file():
                    errors.append(f"{sid}: mapped test file does not exist")
                elif mapping["test"] not in candidate.read_text(encoding="utf-8"):
                    errors.append(f"{sid}: mapped test symbol not found")
        requirements = row["evidence_requirements"]
        if not isinstance(requirements, list) or not requirements or not all(isinstance(x, str) and x.strip() for x in requirements):
            errors.append(f"{sid}: evidence_requirements must be non-empty strings")
        refs = row["evidence_refs"]
        if not isinstance(refs, list):
            errors.append(f"{sid}: evidence_refs must be an array")
            refs = []
        if row["execution_status"] == "PASS":
            if row["implementation_status"] != "IMPLEMENTED":
                errors.append(f"{sid}: PASS requires IMPLEMENTED status")
            if not refs:
                errors.append(f"{sid}: PASS requires evidence_refs")
        for ref in refs:
            if not isinstance(ref, dict):
                errors.append(f"{sid}: evidence reference must be an object")
                continue
            if not SHA_RE.fullmatch(str(ref.get("source_sha", ""))):
                errors.append(f"{sid}: evidence source_sha must be a full lowercase commit SHA")
            if not isinstance(ref.get("command"), str) or not ref["command"].strip():
                errors.append(f"{sid}: evidence command is required")
            if ref.get("exit_code") != 0:
                errors.append(f"{sid}: passing evidence requires exit_code 0")
            if not isinstance(ref.get("uri"), str) or not ref["uri"].strip():
                errors.append(f"{sid}: evidence URI is required")
    if len(ids) != len(set(ids)):
        errors.append("duplicate event IDs")
    if set(ids) != EXPECTED_IDS:
        errors.append("event IDs must be exactly INV-001 through INV-024")
    return errors


def main() -> int:
    try:
        data = json.loads(REGISTRY.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"FAIL: cannot load event registry: {exc}", file=sys.stderr)
        return 1
    errors = validate(data)
    if errors:
        print("\n".join(f"FAIL: {error}" for error in errors), file=sys.stderr)
        return 1
    rows = data["scenarios"]
    specified = sum(row["implementation_status"] == "SPECIFIED_NOT_IMPLEMENTED" for row in rows)
    print(f"PASS: {len(rows)} unique event contracts; {specified} explicitly not implemented; none promoted to executed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
