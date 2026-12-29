"""Executable structural checks for the bounded ALR verifier eventuality catalog."""
import json
from pathlib import Path

from jsonschema import Draft202012Validator


DIMENSIONS = {
    "detection", "classification", "handling",
    "persistence", "governance", "verification",
}
UEE_STATUSES = {
    "not_assessed", "unmapped", "partially_mapped", "mapped",
    "verified", "regression_detected", "blocked", "inconclusive",
}


def test_alr_eventuality_catalog_matches_schema_and_uee_assurance_contract():
    root = Path(__file__).resolve().parents[1]
    catalog = json.loads((root / "schemas/alr_eventuality_catalog.json").read_text())
    schema = json.loads((root / "schemas/alr_eventuality_catalog.schema.json").read_text())
    Draft202012Validator.check_schema(schema)
    errors = list(Draft202012Validator(schema).iter_errors(catalog))
    assert not errors, [error.message for error in errors]

    ids = [event["id"] for event in catalog["events"]]
    assert len(ids) == len(set(ids))
    assert len(ids) == 15
    assert catalog["assurance_contract"]["source_commit"] == "28d424b27227635913f6e250a7253e964f73462d"
    assert set(catalog["assurance_contract"]["dimensions"]) == DIMENSIONS
    for event in catalog["events"]:
        assessments = event["assessments"]
        assert len(assessments) == 6
        assert {item["dimension"] for item in assessments} == DIMENSIONS
        for assessment in assessments:
            assert assessment["status"] in UEE_STATUSES
            if assessment["status"] == "verified":
                assert any(e["outcome"] == "pass" for e in assessment["evidence"])
                for evidence in assessment["evidence"]:
                    assert len(evidence["commit"]) == 40
                    assert len(evidence["sha256"]) == 64
        if event["status"] == "PASS":
            assert event["test_ref"], f"{event['id']} claims PASS without an executable test reference"
        else:
            assert event["status"] in {
                "NOT_TESTED", "NOT_IMPLEMENTED", "BLOCKED", "FAIL", "NOT_APPLICABLE"
            }

    for dimension in catalog["coverage"].values():
        assert 0 <= dimension["tested"] <= dimension["implemented"] <= dimension["total"]
