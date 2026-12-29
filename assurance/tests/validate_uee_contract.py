#!/usr/bin/env python3
"""Conformance tests for IMIA's pinned UEE coverage-export v1 schema.

This checks interchange shape only. It does not authenticate source commits,
prove that referenced tests ran, or authorize TECT-X state transitions.
"""
from __future__ import annotations

import copy
import json
from pathlib import Path

from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[2]
SCHEMA_PATH = ROOT / "assurance" / "schemas" / "imia-coverage-export.v1.schema.json"
FIXTURE_PATH = ROOT / "assurance" / "tests" / "fixtures" / "imia-coverage-export.v1.json"


def load_json(path: Path):
    with path.open(encoding="utf-8") as handle:
        return json.load(handle)


def main() -> None:
    schema = load_json(SCHEMA_PATH)
    fixture = load_json(FIXTURE_PATH)
    Draft202012Validator.check_schema(schema)
    validator = Draft202012Validator(schema)

    errors = sorted(validator.iter_errors(fixture), key=lambda error: list(error.path))
    assert not errors, "\n".join(error.message for error in errors)

    # Source status and applicability are data, not a derived promotion.
    applicable, excluded = fixture["events"]
    assert applicable["detection"] == "PASS"
    assert applicable["handling"] == "BLOCKED"
    assert excluded["applicable"] is False
    assert all(
        excluded[key] == "NOT_APPLICABLE"
        for key in ("detection", "classification", "handling", "evidence", "recovery", "governance")
    )

    cases = []
    bad = copy.deepcopy(fixture)
    bad["schema_version"] = "2.0.0"
    cases.append(("unsupported schema version", bad))

    bad = copy.deepcopy(fixture)
    bad["unexpected"] = True
    cases.append(("unknown top-level field", bad))

    bad = copy.deepcopy(fixture)
    del bad["events"][0]["test_ref"]
    cases.append(("PASS without test provenance", bad))

    bad = copy.deepcopy(fixture)
    bad["events"][1]["exclusion_reason"] = ""
    cases.append(("empty exclusion reason", bad))

    bad = copy.deepcopy(fixture)
    bad["events"][1]["recovery"] = "NOT_TESTED"
    cases.append(("partial NOT_APPLICABLE exclusion", bad))

    bad = copy.deepcopy(fixture)
    bad["events"][0]["detection"] = "VERIFIED"
    cases.append(("unknown status must not be coerced", bad))

    for label, payload in cases:
        if validator.is_valid(payload):
            raise AssertionError(f"schema unexpectedly accepted: {label}")

    print("UEE coverage v1 schema: PASS")
    print("Valid shared fixture: PASS")
    print(f"Rejected adversarial schema cases: {len(cases)}/{len(cases)} PASS")
    print("Semantic duplicate-ID and source/host identity checks remain Rust/runtime responsibilities.")


if __name__ == "__main__":
    main()
