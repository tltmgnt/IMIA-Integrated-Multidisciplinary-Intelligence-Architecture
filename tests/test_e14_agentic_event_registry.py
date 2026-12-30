from __future__ import annotations

import copy
import importlib.util
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "e14_event_registry_validator", ROOT / "tools" / "validate_e14_agentic_event_registry.py"
)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(MODULE)


def load_registry():
    return json.loads(
        (ROOT / "docs" / "E14_AGENTIC_EVENTUALITY_REGISTRY.json").read_text(encoding="utf-8")
    )


class TestE14AgenticEventRegistry(unittest.TestCase):
    def test_registry_contract_and_eventuality_completeness(self):
        data = load_registry()
        self.assertEqual(MODULE.validate(data), [])
        self.assertEqual(len(data["scenarios"]), 24)
        self.assertTrue(all(row["execution_status"] == "NOT_RUN" for row in data["scenarios"]))
        self.assertTrue(all(row["implementation_status"] == "SPECIFIED_NOT_IMPLEMENTED" for row in data["scenarios"]))

    def test_duplicate_event_is_rejected(self):
        data = load_registry()
        data["scenarios"][1]["id"] = data["scenarios"][0]["id"]
        self.assertTrue(any("duplicate event IDs" in error for error in MODULE.validate(data)))

    def test_missing_event_is_rejected(self):
        data = load_registry()
        data["scenarios"].pop()
        self.assertTrue(any("exactly INV-001 through INV-024" in error for error in MODULE.validate(data)))

    def test_unknown_event_disposition_is_rejected(self):
        data = load_registry()
        data["scenarios"][0]["expected_tect_x"] = "IGNORE"
        self.assertTrue(any("invalid TECT-X" in error for error in MODULE.validate(data)))

    def test_unimplemented_event_cannot_be_marked_pass(self):
        data = load_registry()
        row = data["scenarios"][0]
        row["execution_status"] = "PASS"
        row["evidence_refs"] = [{
            "source_sha": "a" * 40,
            "command": "python -m unittest",
            "exit_code": 0,
            "uri": "https://example.invalid/run",
        }]
        self.assertTrue(any("PASS requires IMPLEMENTED" in error for error in MODULE.validate(data)))

    def test_pass_without_evidence_is_rejected(self):
        data = load_registry()
        row = data["scenarios"][0]
        row["implementation_status"] = "IMPLEMENTED"
        row["execution_status"] = "PASS"
        self.assertTrue(any("PASS requires evidence_refs" in error for error in MODULE.validate(data)))

    def test_malformed_evidence_is_rejected(self):
        data = load_registry()
        row = data["scenarios"][0]
        row["implementation_status"] = "IMPLEMENTED"
        row["execution_status"] = "PASS"
        row["evidence_refs"] = [{
            "source_sha": "short",
            "command": "test",
            "exit_code": 1,
            "uri": "",
        }]
        errors = MODULE.validate(data)
        self.assertTrue(any("full lowercase commit SHA" in error for error in errors))
        self.assertTrue(any("exit_code 0" in error for error in errors))

    def test_test_mapping_cannot_escape_repository(self):
        data = load_registry()
        data["scenarios"][0]["test_mapping"]["path"] = "../../outside.py"
        self.assertTrue(any("escapes repository" in error for error in MODULE.validate(data)))

    def test_required_governance_policy_is_fail_closed(self):
        data = load_registry()
        data["policy"]["unknown_never_pass"] = False
        self.assertTrue(any("unknown_never_pass must be true" in error for error in MODULE.validate(data)))

    def test_non_object_registry_is_rejected(self):
        self.assertTrue(MODULE.validate([]))


if __name__ == "__main__":
    unittest.main()
