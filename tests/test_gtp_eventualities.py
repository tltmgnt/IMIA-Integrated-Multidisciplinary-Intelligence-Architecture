import json
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator

from scripts.validate_gtp_eventualities import CATALOG, SCHEMA, validate


def test_gtp_eventuality_catalog_and_schema_are_valid():
    counts = validate()
    assert sum(counts["detection"].values()) == 23
    assert counts["detection"] == {"NOT_TESTED": 23}
    assert all(counts[d] == {"NOT_TESTED": 23} for d in counts)


def test_unknown_event_remains_unclassified_and_requires_investigation():
    catalog = json.loads(CATALOG.read_text(encoding="utf-8"))
    unknown = next(item for item in catalog["events"] if item["event_scope_id"] == "GTP-01-023")
    assert unknown["canonical_event_id"] == "UNCLASSIFIED"
    assert unknown["investigation_required"] is True
    assert all(status == "NOT_TESTED" for status in unknown["coverage"].values())


def test_catalog_rejects_unauthorized_canonical_mapping():
    catalog = json.loads(CATALOG.read_text(encoding="utf-8"))
    catalog["events"][0]["canonical_event_id"] = "E001"
    schema = json.loads(SCHEMA.read_text(encoding="utf-8"))
    errors = list(Draft202012Validator(schema).iter_errors(catalog))
    assert errors


def test_catalog_rejects_pass_without_exact_commit_and_implementation(tmp_path):
    catalog = json.loads(CATALOG.read_text(encoding="utf-8"))
    catalog["events"][0]["coverage"]["detection"] = "PASS"
    bad_path = tmp_path / "catalog.json"
    bad_path.write_text(json.dumps(catalog), encoding="utf-8")
    with pytest.raises(ValueError, match="PASS without implementation"):
        validate(bad_path, SCHEMA)


def test_duplicate_local_scope_ids_are_rejected(tmp_path):
    catalog = json.loads(CATALOG.read_text(encoding="utf-8"))
    catalog["events"][1]["event_scope_id"] = catalog["events"][0]["event_scope_id"]
    bad_path = tmp_path / "catalog.json"
    bad_path.write_text(json.dumps(catalog), encoding="utf-8")
    with pytest.raises(ValueError, match="duplicate"):
        validate(bad_path, SCHEMA)
