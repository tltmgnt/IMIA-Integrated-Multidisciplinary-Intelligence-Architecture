import json
from pathlib import Path

from jsonschema import Draft202012Validator


ROOT = Path(__file__).resolve().parents[1]
CATALOG_PATH = ROOT / "docs/assurance/ALR_04_EVENTUALITY_CATALOG.json"
SCHEMA_PATH = ROOT / "docs/assurance/ALR_04_EVENTUALITY_CATALOG.schema.json"


def test_alr04_eventuality_catalog_matches_schema():
    catalog = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(schema)
    Draft202012Validator(schema).validate(catalog)


def test_alr04_eventuality_ids_are_unique_and_not_assumed_passed():
    catalog = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
    ids = [event["id"] for event in catalog["events"]]
    assert len(ids) == len(set(ids))
    assert all(event["status"] in {"NOT_TESTED", "BLOCKED"} for event in catalog["events"])
