import json
from pathlib import Path

from jsonschema import Draft202012Validator


ROOT = Path(__file__).resolve().parents[1]


def test_alr06_eventuality_catalog_matches_schema_and_has_unique_ids():
    schema = json.loads(
        (ROOT / "schemas/alr_06_eventuality_catalog.schema.json").read_text()
    )
    catalog = json.loads(
        (ROOT / "schemas/alr_06_eventuality_catalog.json").read_text()
    )
    Draft202012Validator.check_schema(schema)
    errors = list(Draft202012Validator(schema).iter_errors(catalog))
    assert not errors, [error.message for error in errors]
    event_ids = [event["event_id"] for event in catalog["events"]]
    assert len(event_ids) == len(set(event_ids))
    assert len(event_ids) == 17


def test_unimplemented_events_are_not_mislabeled_as_tested_or_passed():
    catalog = json.loads(
        (ROOT / "schemas/alr_06_eventuality_catalog.json").read_text()
    )
    for event in catalog["events"]:
        if event["status"] == "NOT_IMPLEMENTED":
            assert event["terminal_disposition"] == "BLOCKED"
        if event["status"] == "PASS":
            assert event["test_reference"]
