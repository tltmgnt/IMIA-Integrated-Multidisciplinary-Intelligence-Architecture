from __future__ import annotations
import copy
import json
from pathlib import Path
import importlib.util

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("fi034_registry_validator", ROOT / "tools" / "validate_fi034_scenario_registry.py")
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(MODULE)

def load_registry():
    return json.loads((ROOT / "docs" / "FI034_AGENTIC_SCENARIO_REGISTRY.json").read_text())

def test_registry_has_exactly_48_unique_scenarios_and_no_execution_claim():
    data = load_registry()
    assert len(data["scenarios"]) == 48
    assert MODULE.validate(data) == []
    assert all(row["execution_status"] == "NOT_RUN" for row in data["scenarios"])

def test_pass_without_evidence_is_rejected():
    data = load_registry()
    data["scenarios"][0]["execution_status"] = "PASS"
    assert any("PASS requires evidence_refs" in error for error in MODULE.validate(data))

def test_duplicate_scenario_id_is_rejected():
    data = load_registry()
    data["scenarios"][1]["id"] = data["scenarios"][0]["id"]
    assert any("duplicate scenario IDs" in error for error in MODULE.validate(data))

def test_missing_candidate_mapping_is_rejected():
    data = load_registry()
    data["scenarios"][0]["mapping"]["path"] = "tests/does_not_exist.py"
    assert any("candidate mapping path missing" in error for error in MODULE.validate(data))

def test_unmapped_scenario_must_be_explicit():
    data = load_registry()
    row = next(item for item in data["scenarios"] if item["coverage_status"] == "UNMAPPED")
    row["mapping"]["kind"] = "pytest"
    assert any("unmapped scenario must declare" in error for error in MODULE.validate(data))
