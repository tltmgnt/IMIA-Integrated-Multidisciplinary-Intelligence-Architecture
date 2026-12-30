"""Structural and evidence-promotion checks for durable scheduler eventualities."""
import json
from pathlib import Path

from jsonschema import Draft202012Validator


DIMENSIONS = {"detection", "classification", "handling", "evidence", "recovery", "governance"}
STATUSES = {"NOT_IMPLEMENTED", "NOT_TESTED", "PASS", "FAIL", "BLOCKED", "NOT_APPLICABLE"}


def test_durable_scheduler_eventuality_catalog_matches_schema_and_preserves_unverified_status():
    root = Path(__file__).resolve().parents[1]
    catalog = json.loads((root / "schemas/alr_durable_scheduler_eventualities.json").read_text())
    schema = json.loads((root / "schemas/alr_durable_scheduler_eventualities.schema.json").read_text())
    Draft202012Validator.check_schema(schema)
    errors = list(Draft202012Validator(schema).iter_errors(catalog))
    assert not errors, [error.message for error in errors]

    events = catalog["events"]
    ids = [event["id"] for event in events]
    assert len(ids) == len(set(ids))
    assert len(events) == 18
    assert set(catalog["dimensions"]) == DIMENSIONS

    for dimension in DIMENSIONS:
        coverage = catalog["coverage"][dimension]
        assert coverage["total"] == len(events)
        assert 0 <= coverage["tested"] <= coverage["implemented"] <= coverage["total"]
        assert "accepted exact-head evidence counts" in coverage["measurement"]

    for event in events:
        assert event["status"] in STATUSES
        assert len(event["assessments"]) == 6
        assert {item["dimension"] for item in event["assessments"]} == DIMENSIONS
        if event["status"] == "PASS":
            assert event["test_ref"], f"{event['id']} cannot PASS without an executable test"
            assert all(
                item["status"] == "verified" and item["evidence"]
                for item in event["assessments"]
            ), f"{event['id']} cannot PASS without six evidence-backed dimensions"
        if event["status"] == "NOT_IMPLEMENTED":
            assert event["test_ref"] is None



def test_scheduler_event_envelope_schema_requires_cancellation_provenance():
    root = Path(__file__).resolve().parents[1]
    schema = json.loads((root / "schemas/alr_scheduler_event.schema.json").read_text())
    Draft202012Validator.check_schema(schema)
    validator = Draft202012Validator(schema)
    valid = {
        "sequence": 1,
        "event_type": "LAB_RESERVATION_CANCELLED",
        "payload": {
            "experiment_id": "exp-1",
            "prior_reservation_digest": "a" * 64,
            "reservation_digest": "b" * 64,
            "reason": "operator cancellation",
            "actor": "operator-1",
            "cancelled_at": "2026-12-30T12:00:00Z",
        },
        "previous_digest": "c" * 64,
        "event_digest": "d" * 64,
    }
    assert validator.is_valid(valid)
    invalid = json.loads(json.dumps(valid))
    del invalid["payload"]["actor"]
    assert not validator.is_valid(invalid)
