from __future__ import annotations

import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "fi034_registry_validator", ROOT / "tools" / "validate_fi034_scenario_registry.py"
)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(MODULE)


def load_registry():
    return json.loads(
        (ROOT / "docs" / "FI034_AGENTIC_SCENARIO_REGISTRY.json").read_text(encoding="utf-8")
    )


def test_registry_has_exactly_48_unique_scenarios_and_no_execution_claim():
    data = load_registry()
    assert len(data["scenarios"]) == 48
    assert MODULE.validate(data) == []
    assert all(row["execution_status"] == "NOT_RUN" for row in data["scenarios"])


def test_pass_without_evidence_is_rejected():
    data = load_registry()
    data["scenarios"][0]["execution_status"] = "PASS"
    assert any("PASS requires evidence_refs" in error for error in MODULE.validate(data))


def test_pass_with_bare_string_evidence_is_rejected():
    data = load_registry()
    data["scenarios"][0]["execution_status"] = "PASS"
    data["scenarios"][0]["evidence_refs"] = ["run-123"]
    assert any("complete revision-bound evidence" in error for error in MODULE.validate(data))


def test_pass_with_incomplete_structured_evidence_is_rejected():
    data = load_registry()
    data["scenarios"][0]["execution_status"] = "PASS"
    data["scenarios"][0]["evidence_refs"] = [{"source_sha": "a" * 40}]
    assert any("complete revision-bound evidence" in error for error in MODULE.validate(data))


def test_complete_revision_bound_evidence_is_accepted():
    data = load_registry()
    data["scenarios"][0]["execution_status"] = "PASS"
    data["scenarios"][0]["evidence_refs"] = [{
        "source_sha": "a" * 40,
        "workflow_run_id": 1234,
        "job_id": 5678,
        "artifact_digest": "b" * 64,
        "uri": "https://example.invalid/evidence.json",
    }]
    assert MODULE.validate(data) == []


def test_duplicate_scenario_id_is_rejected():
    data = load_registry()
    data["scenarios"][1]["id"] = data["scenarios"][0]["id"]
    assert any("duplicate scenario IDs" in error for error in MODULE.validate(data))


def test_missing_candidate_mapping_is_rejected():
    data = load_registry()
    data["scenarios"][0]["mapping"]["path"] = "tests/does_not_exist.py"
    assert any("candidate mapping path missing" in error for error in MODULE.validate(data))


def test_unmapped_scenario_requires_explanation():
    data = load_registry()
    row = next(item for item in data["scenarios"] if item["coverage_status"] == "UNMAPPED")
    row["mapping"]["reason"] = ""
    assert any("unmapped scenario requires a reason" in error for error in MODULE.validate(data))


def test_mapping_path_cannot_escape_repository(tmp_path):
    data = load_registry()
    repository_root = tmp_path / "repository"
    repository_root.mkdir()
    outside = tmp_path / "outside.py"
    outside.write_text("# existing file outside repository", encoding="utf-8")
    data["scenarios"][0]["mapping"]["path"] = "../outside.py"
    errors = MODULE.validate(data, repository_root)
    assert any("escapes repository" in error for error in errors)


def test_invalid_disposition_is_rejected():
    data = load_registry()
    data["scenarios"][0]["expected_disposition"] = "MAYBE"
    assert any("invalid expected_disposition" in error for error in MODULE.validate(data))


def test_policy_must_require_test_level_review():
    data = load_registry()
    data["policy"]["coverage_requires_test_level_review"] = False
    assert any("coverage_requires_test_level_review must be true" in error for error in MODULE.validate(data))
