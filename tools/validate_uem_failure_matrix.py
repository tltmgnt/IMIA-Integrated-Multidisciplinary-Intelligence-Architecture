#!/usr/bin/env python3
"""Validate the UEM-Ω failure-class matrix without promoting coverage."""
from __future__ import annotations
import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_PATH = ROOT / "docs/assurance/UEM_FAILURE_EVENTUALITY_MATRIX_V1.json"
EXPECTED = {f"F{i:02d}" for i in range(1, 26)}
EXPECTED_SEARCH = {"UNEXPLORED", "DISCOVERED", "EXPANDED", "SEARCHED", "ELIMINATED", "UNRESOLVED", "REOPENED"}
EXPECTED_ASSURANCE = {"NOT_ASSESSED", "BLOCKED", "REQUIRES_REVIEW", "VERIFIED_WITHIN_SCOPE", "REJECTED"}

def validate(value: Any) -> list[str]:
    """Return deterministic errors; malformed values never raise."""
    if not isinstance(value, dict):
        return ["matrix must be an object"]
    errors: list[str] = []
    if value.get("schema_version") != "imia.uem_omega.failure_matrix.v1":
        errors.append("unsupported schema_version")
    if value.get("authority") != "NON_AUTHORITATIVE_DISCOVERY_TAXONOMY":
        errors.append("authority must remain non-authoritative")
    if value.get("status") != "PROPOSED_NOT_COVERAGE_EVIDENCE":
        errors.append("status must not claim coverage evidence")
    scope = value.get("scope")
    if not isinstance(scope, str) or "does not enumerate all possible events" not in scope:
        errors.append("scope must disclaim universal exhaustive enumeration")
    classes = value.get("failure_classes")
    if not isinstance(classes, list):
        return errors + ["failure_classes must be a list"]
    ids: list[str] = []
    codes: list[str] = []
    for index, item in enumerate(classes):
        prefix = f"failure_classes[{index}]"
        if not isinstance(item, dict):
            errors.append(f"{prefix} must be an object")
            continue
        event_id, code = item.get("id"), item.get("code")
        if isinstance(event_id, str):
            ids.append(event_id)
        if isinstance(code, str):
            codes.append(code)
        if event_id != f"F{index + 1:02d}":
            errors.append(f"{prefix}.id must be F{index + 1:02d}")
        for field in ("code", "description"):
            if not isinstance(item.get(field), str) or not item[field].strip():
                errors.append(f"{prefix}.{field} must be non-empty")
        if item.get("examples_are_noncanonical") is not True:
            errors.append(f"{prefix} examples must remain noncanonical")
    if len(classes) != 25 or set(ids) != EXPECTED or len(ids) != len(set(ids)):
        errors.append("matrix must contain exactly unique failure IDs F01-F25")
    if len(codes) != len(set(codes)):
        errors.append("failure class codes must be unique")
    for field, expected in (("search_statuses", EXPECTED_SEARCH), ("assurance_statuses", EXPECTED_ASSURANCE)):
        items = value.get(field)
        if not isinstance(items, list) or any(not isinstance(x, str) for x in items) or len(items) != len(set(items)) or set(items) != expected:
            errors.append(f"{field} must contain exactly the declared unique statuses")
    compatibility = value.get("compatibility")
    flags = ("canonical_event_ids_immutable", "operational_scenario_ids_immutable", "taxonomy_classes_do_not_allocate_event_ids", "class_membership_does_not_approve_semantic_crosswalks")
    if not isinstance(compatibility, dict):
        errors.append("compatibility must be an object")
    else:
        for field in flags:
            if compatibility.get(field) is not True:
                errors.append(f"compatibility.{field} must be true")
    governance = value.get("governance")
    policies = ("unknown_event_policy", "coverage_policy", "search_policy", "reopen_policy")
    if not isinstance(governance, dict):
        errors.append("governance must be an object")
    else:
        for field in policies:
            if not isinstance(governance.get(field), str) or not governance[field].strip():
                errors.append(f"governance.{field} must be non-empty")
        if not isinstance(governance.get("fail_closed_conditions"), list) or not governance["fail_closed_conditions"]:
            errors.append("governance.fail_closed_conditions must be a non-empty list")
    return errors

def main() -> int:
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_PATH
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"LOAD_ERROR: {exc}", file=sys.stderr)
        return 2
    errors = validate(value)
    if errors:
        print("\\n".join(f"ERROR: {error}" for error in errors), file=sys.stderr)
        return 1
    print("PASS: 25 unique failure classes and controlled search/assurance states")
    print("PASS: taxonomy-only authority; no event IDs or coverage promoted")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
