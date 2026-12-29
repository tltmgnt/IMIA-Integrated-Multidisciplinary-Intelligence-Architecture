"""Executable structural checks for the bounded ALR verifier eventuality catalog."""
import json
from pathlib import Path

from jsonschema import Draft202012Validator


def test_alr_eventuality_catalog_matches_schema_and_has_unique_ids():
    root = Path(__file__).resolve().parents[1]
    catalog = json.loads((root / "schemas/alr_eventuality_catalog.json").read_text())
    schema = json.loads((root / "schemas/alr_eventuality_catalog.schema.json").read_text())
    Draft202012Validator.check_schema(schema)
    errors = list(Draft202012Validator(schema).iter_errors(catalog))
    assert not errors, [error.message for error in errors]

    ids = [event["id"] for event in catalog["events"]]
    assert len(ids) == len(set(ids))
    assert len(ids) == 15
    for event in catalog["events"]:
        if event["status"] == "PASS":
            assert event["test_ref"], f"{event['id']} claims PASS without an executable test reference"
        else:
            assert event["status"] in {
                "NOT_TESTED", "NOT_IMPLEMENTED", "BLOCKED", "FAIL", "NOT_APPLICABLE"
            }

    for dimension in catalog["coverage"].values():
        assert 0 <= dimension["tested"] <= dimension["implemented"] <= dimension["total"]
