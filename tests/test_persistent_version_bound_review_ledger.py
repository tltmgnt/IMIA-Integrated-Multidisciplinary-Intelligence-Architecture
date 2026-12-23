from pathlib import Path

import pytest

from imia.campaign_adjudication_audit import AdjudicationLedger
from imia.evidence_backed_claim_controller import (
    assess_evidence_currentness, record_adjudication, record_evidence_change,
)
from imia.proof_registry import Claim, ProofRegistry
from imia.cross_campaign_adjudication import REVIEW_SCHEMA


def sample():
    hypothesis = {
        "hypothesis_id": "H-1", "kind": "CROSS_CAMPAIGN_STRUCTURE", "status": "PROPOSED",
        "basis": {
            "campaigns": ["riemann-hypothesis", "hodge-conjecture"],
            "run_ids": ["r1", "r2"], "evidence_ids": ["e1", "e2"],
            "reproduction_assurance": {
                "state": "MATCHED_OUTPUT", "scientific_independence_established": False,
                "runs": [{"run_id": "r1", "state": "MATCHED_OUTPUT"},
                         {"run_id": "r2", "state": "MATCHED_OUTPUT"}],
            },
        },
    }
    review = {
        "schema": REVIEW_SCHEMA, "review_id": "rv1", "reviewer": "expert-1",
        "review_record_id": "rec1", "reviewed_at": "2026-12-23T12:00:00Z",
        "scope_equivalence": "APPROVED", "definitions_audited": True,
        "adversarial_review_completed": True,
        "reviewed_campaigns": ["riemann-hypothesis", "hodge-conjecture"],
        "reviewed_evidence_ids": ["e1", "e2"],
    }
    registry = ProofRegistry(claims=[
        Claim("H-1", "A proposed cross-campaign structure.", "PROPOSED", ("e1", "e2"))
    ])
    return registry, hypothesis, review, AdjudicationLedger()


def versions(a="a", b="b"):
    return {"e1": a * 64, "e2": b * 64}


def test_persisted_ledger_round_trip_and_chain_verification(tmp_path: Path):
    _, _, _, ledger = sample()
    ledger.append_adjudication("H-1", "reviewer", "a" * 64, ["e1"], "b" * 64,
                               {"e1": "c" * 64})
    path = tmp_path / "audit" / "ledger.json"
    saved = ledger.save(path)
    loaded = AdjudicationLedger.load(path)
    assert saved["verified"] is True
    assert loaded.verify().valid
    assert loaded.events == ledger.events


def test_load_rejects_tampered_persisted_ledger(tmp_path: Path):
    _, _, _, ledger = sample()
    ledger.append_adjudication("H-1", "reviewer", "a" * 64, ["e1"], "b" * 64)
    path = tmp_path / "ledger.json"
    ledger.save(path)
    raw = ledger.to_dict()
    raw["events"][0]["reviewer"] = "tampered"
    path.write_text(__import__("json").dumps(raw), encoding="utf-8")
    with pytest.raises(ValueError, match="invalid persisted ledger"):
        AdjudicationLedger.load(path)


def test_version_bound_review_detects_changed_content_digest():
    registry, hypothesis, review, ledger = sample()
    result = record_adjudication(registry, hypothesis, review, ledger, versions())
    assert result["decision"] == "RECORDED"
    assert result["evidence_version_bound"] is True
    assert assess_evidence_currentness(ledger, "H-1", ["e1", "e2"], versions())["state"] == "CURRENT"
    changed = assess_evidence_currentness(ledger, "H-1", ["e1", "e2"], versions(a="d"))
    assert changed["state"] == "STALE"
    assert changed["re_adjudication_required"] is True


def test_version_bound_review_requires_versions_for_currentness():
    registry, hypothesis, review, ledger = sample()
    record_adjudication(registry, hypothesis, review, ledger, versions())
    result = assess_evidence_currentness(ledger, "H-1", ["e1", "e2"])
    assert result["state"] == "VERSION_UNVERIFIED"
    assert result["re_adjudication_required"] is True


def test_version_map_must_cover_exact_reviewed_evidence():
    registry, hypothesis, review, ledger = sample()
    result = record_adjudication(registry, hypothesis, review, ledger, {"e1": "a" * 64})
    assert result["decision"] == "BLOCKED"
    assert ledger.events == ()


def test_evidence_change_is_audited_and_does_not_promote_claim():
    _, _, _, ledger = sample()
    event = record_evidence_change(ledger, "H-1", versions(), "source revision")
    assert event["event_type"] == "EVIDENCE_VERSION_CHANGED"
    assert event["re_adjudication_required"] is True
    assert ledger.verify().valid


def test_invalid_ledger_cannot_be_saved(tmp_path: Path):
    _, _, _, ledger = sample()
    ledger._events.append({"broken": True})
    with pytest.raises(ValueError, match="refusing to persist invalid ledger"):
        ledger.save(tmp_path / "bad.json")
