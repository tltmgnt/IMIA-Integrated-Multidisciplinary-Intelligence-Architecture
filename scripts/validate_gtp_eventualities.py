"""Fail-closed validation for the GTP-01 local eventuality overlay."""
from __future__ import annotations

import json
from pathlib import Path
import sys

from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[1]
CATALOG = ROOT / "research" / "general-theorem" / "EVENTUALITY_CATALOG.json"
SCHEMA = ROOT / "research" / "general-theorem" / "EVENTUALITY_CATALOG.schema.json"
DIMENSIONS = ("detection", "classification", "handling", "evidence", "recovery", "governance")


def validate(catalog_path: Path = CATALOG, schema_path: Path = SCHEMA) -> dict[str, int]:
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    catalog = json.loads(catalog_path.read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(schema)
    errors = sorted(Draft202012Validator(schema).iter_errors(catalog),
                    key=lambda error: list(map(str, error.path)))
    if errors:
        raise ValueError("; ".join(
            f"{'/'.join(map(str, error.path)) or '<root>'}: {error.message}"
            for error in errors
        ))
    events = catalog["events"]
    ids = [event["event_scope_id"] for event in events]
    if len(ids) != len(set(ids)):
        raise ValueError("duplicate GTP local event scope ID")
    if len(events) != 23:
        raise ValueError(f"expected 23 identified GTP-01 eventualities, found {len(events)}")
    unknown = [event for event in events if event["event_scope_id"] == "GTP-01-023"]
    if len(unknown) != 1 or unknown[0]["canonical_event_id"] != "UNCLASSIFIED" or not unknown[0]["investigation_required"]:
        raise ValueError("unknown-event route must remain explicitly UNCLASSIFIED and investigation-required")
    counts = {dimension: {} for dimension in DIMENSIONS}
    for event in events:
        if event["canonical_event_id"] != "UNCLASSIFIED":
            raise ValueError("local overlay must not self-assign canonical E001-E160 mappings")
        if not (ROOT / event["test_reference"]).is_file():
            raise ValueError(f"missing test reference: {event['test_reference']}")
        for dimension, status in event["coverage"].items():
            counts[dimension][status] = counts[dimension].get(status, 0) + 1
            if status == "PASS":
                if not event["implementation_reference"] or not event["tested_commit"]:
                    raise ValueError(f"{event['event_scope_id']} claims PASS without implementation and exact commit")
    return counts


if __name__ == "__main__":
    try:
        report = validate()
    except (OSError, json.JSONDecodeError, ValueError) as exc:
        print(f"GTP eventuality validation FAILED: {exc}", file=sys.stderr)
        raise SystemExit(1) from exc
    print(json.dumps({"events": 23, "coverage": report}, indent=2, sort_keys=True))
