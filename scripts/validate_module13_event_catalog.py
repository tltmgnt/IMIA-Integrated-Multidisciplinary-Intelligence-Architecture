"""Validate the Module 13 local event taxonomy without changing E001-E160."""
from __future__ import annotations

import json
from pathlib import Path

import jsonschema

from imia.tect_event_lifecycle import EVENT_SCOPE_IDS

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "research/p-vs-np/eventuality"
CATALOG = BASE / "MODULE_13_EVENT_CATALOG.json"
SCHEMA = BASE / "MODULE_13_EVENT_CATALOG.schema.json"
EVENT_SCHEMA = BASE / "EVENT_SCHEMA.json"


def main() -> None:
    catalog = json.loads(CATALOG.read_text(encoding="utf-8"))
    schema = json.loads(SCHEMA.read_text(encoding="utf-8"))
    event_schema = json.loads(EVENT_SCHEMA.read_text(encoding="utf-8"))
    jsonschema.Draft202012Validator.check_schema(schema)
    jsonschema.Draft202012Validator.check_schema(event_schema)
    jsonschema.validate(instance=catalog, schema=schema)
    events = catalog["events"]
    ids = [event["local_event_id"] for event in events]
    types = [event["event_type"] for event in events]
    if len(ids) != len(set(ids)):
        raise SystemExit("duplicate Module 13 local event IDs")
    if len(types) != len(set(types)):
        raise SystemExit("duplicate Module 13 event types")
    expected = {event_type: event_id for event_type, event_id in EVENT_SCOPE_IDS.items()}
    actual = {event["event_type"]: event["local_event_id"] for event in events}
    if actual != expected:
        raise SystemExit("Module 13 catalog and executable event scope IDs disagree")
    if catalog["canonical_catalog"] != (
        "research/p-vs-np/eventuality/EVENTUALITY_CATALOG.json"
    ):
        raise SystemExit("Module 13 catalog must identify the canonical registry it extends")
    print(f"validated {len(events)} scoped Module 13 event types")


if __name__ == "__main__":
    main()
