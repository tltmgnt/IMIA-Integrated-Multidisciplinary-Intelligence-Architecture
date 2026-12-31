from __future__ import annotations

import json
from pathlib import Path

import pytest

from scripts.reconcile_eventuality_catalogs import reconcile


def _write(path: Path, value: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value), encoding="utf-8")


def _event(event_id: str, label: str, **extra: object) -> dict:
    return {"event_id": event_id, "trigger": label, **extra}


def _fixture(root: Path) -> None:
    base = root / "research/p-vs-np/eventuality"
    events = [_event(f"E{i:03d}", f"Canonical event {i}") for i in range(1, 161)]
    _write(base / "EVENTUALITY_CATALOG.json", {"events": events})
    _write(base / "UNIVERSAL_EVENTUALITY_REGISTRY.json", {
        "events": [
            {"event_id": event["event_id"], "coverage": {
                name: "NOT_IMPLEMENTED" for name in
                ("detection", "classification", "handling", "evidence_persistence", "recovery", "governance")
            }}
            for event in events
        ]
    })
    _write(root / "docs/PR_REPAIR_RUNTIME_EVENTUALITY_CATALOG.json", {
        "events": [
            _event("REPAIR-001", "Workflow times out"),
            _event("REPAIR-002", "Malformed input", canonical_event_id="E001",
                   classification_status="UNCLASSIFIED"),
            _event("REPAIR-003", "Authorized mapping", canonical_event_id="E002",
                   classification_status="APPROVED"),
        ]
    })
    _write(root / "schemas/alr_durable_scheduler_eventualities.json", {
        "events": [{"id": "ALR-001", "trigger": "Workflow times out"}]
    })


def test_reconciliation_keeps_local_events_unmapped_without_approval(tmp_path: Path) -> None:
    _fixture(tmp_path)
    report = reconcile(tmp_path)
    assert report["canonical"]["event_count"] == 160
    assert report["local"]["event_count"] == 4
    assert report["local"]["approved_canonical_mappings"] == 1
    assert report["local"]["unmapped_events"] == 3
    assert report["local"]["by_scope"] == {
        "alr-durable-scheduler": 1, "pr-repair-runtime": 3
    }


def test_exact_label_overlap_is_candidate_not_canonical_mapping(tmp_path: Path) -> None:
    _fixture(tmp_path)
    report = reconcile(tmp_path)
    candidate = report["local"]["exact_label_duplicate_candidates"][0]
    assert candidate["normalized_label"] == "workflow times out"
    assert len(candidate["occurrences"]) == 2
    assert report["local"]["approved_canonical_mappings"] == 1


def test_canonical_catalog_gap_fails_closed(tmp_path: Path) -> None:
    _fixture(tmp_path)
    path = tmp_path / "research/p-vs-np/eventuality/EVENTUALITY_CATALOG.json"
    catalog = json.loads(path.read_text())
    catalog["events"].pop()
    path.write_text(json.dumps(catalog))
    with pytest.raises(ValueError, match="ordered unique IDs"):
        reconcile(tmp_path)


def test_invalid_or_unapproved_canonical_claim_is_reported(tmp_path: Path) -> None:
    _fixture(tmp_path)
    path = tmp_path / "docs/PR_REPAIR_RUNTIME_EVENTUALITY_CATALOG.json"
    catalog = json.loads(path.read_text())
    catalog["events"][0]["canonical_event_id"] = "E999"
    catalog["events"][0]["classification_status"] = "APPROVED"
    path.write_text(json.dumps(catalog))
    report = reconcile(tmp_path)
    assert report["local"]["invalid_or_unapproved_mappings"][0]["claimed_canonical_event_id"] == "E999"


def test_source_digest_is_deterministic(tmp_path: Path) -> None:
    _fixture(tmp_path)
    first = reconcile(tmp_path)["source_digest_sha256"]
    second = reconcile(tmp_path)["source_digest_sha256"]
    assert first == second
