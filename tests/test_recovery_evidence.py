from datetime import datetime, timezone

import pytest

from imia.campaign_evidence_registry import (
    CampaignEvidenceRegistry,
    CampaignExecutionRecord,
    ReproductionArtifact,
    canonical_digest,
)
from imia.evidence import EvidenceRecord
from imia.proof_registry import Claim, ProofRegistry
from imia.recovery_evidence import EVENT_TYPE, record_reproduction_artifact
from imia.research_event_store import ResearchEventStore


def make_fixture():
    proof = ProofRegistry(claims=[
        Claim("claim-1", "Synthetic test claim", "UNDER_REVIEW", ("ev-1",))
    ])
    registry = CampaignEvidenceRegistry(proof)
    registry.register_evidence(EvidenceRecord(
        evidence_id="ev-1", source_id="fixture", locator="https://example.org/fixture",
        evidence_type="computational-output",
        collected_at=datetime.now(timezone.utc).isoformat(),
        method="synthetic-test", description="Synthetic fixture only",
    ))
    output = {"value": [1, 2, 3], "status": "bounded_test"}
    digest = canonical_digest(output)
    reproduction = ReproductionArtifact(
        "rep-1", "independent-impl", "independent-operator", "independent-env",
        "2026-12-29T00:00:00Z", output, digest, "independent-replay",
        input_digest="a" * 64,
    )
    record = CampaignExecutionRecord(
        "run-1", "p-vs-np", "claim-1",
        "2026-12-28T23:00:00Z", "2026-12-28T23:01:00Z",
        "bounded-test", "primary-impl", "primary-operator", "primary-env",
        {"seed": 17, "input_digest": "a" * 64}, output, digest, ("ev-1",), reproduction,
    )
    registry.register_campaign(record)
    return registry, record


def test_record_reproduction_artifact_appends_review_required_event(tmp_path):
    registry, record = make_fixture()
    store = ResearchEventStore(tmp_path / "events.sqlite3")
    event = record_reproduction_artifact(store, "session-1", registry, record.run_id,
                                         recorded_at="2026-12-29T01:00:00Z")
    assert event["event_type"] == EVENT_TYPE
    payload = event["payload"]
    assert payload["reproduction_claim_status"] == "RECORDED_UNVERIFIED"
    assert payload["output_agreement"] is True
    assert payload["identity_authentication"] == "NOT_ESTABLISHED"
    assert payload["independent_execution"].startswith("ASSERTED_BY")
    assert payload["claim_state_transition"] == "NONE"
    assert payload["evidence_promotion"] == "NOT_AUTHORIZED"
    assert payload["tect_x_governance"] == "REVIEW_REQUIRED"
    assert store.verify("session-1")["event_count"] == 1


def test_same_reproduction_record_is_idempotent(tmp_path):
    registry, record = make_fixture()
    store = ResearchEventStore(tmp_path / "events.sqlite3")
    first = record_reproduction_artifact(store, "session-1", registry, record.run_id,
                                         recorded_at="2026-12-29T01:00:00Z")
    second = record_reproduction_artifact(store, "session-1", registry, record.run_id,
                                          recorded_at="2026-12-29T02:00:00Z")
    assert first == second
    assert store.verify("session-1")["event_count"] == 1


def test_changed_reproduction_content_for_same_run_fails_closed(tmp_path):
    registry, record = make_fixture()
    store = ResearchEventStore(tmp_path / "events.sqlite3")
    record_reproduction_artifact(store, "session-1", registry, record.run_id)
    changed = ReproductionArtifact(**{
        **record.reproduction.__dict__, "method": "different-replay-method",
    })
    registry.campaigns[record.run_id] = CampaignExecutionRecord(**{
        **record.__dict__, "reproduction": changed,
    })
    with pytest.raises(ValueError, match="different reproduction record"):
        record_reproduction_artifact(store, "session-1", registry, record.run_id)
    assert store.verify("session-1")["event_count"] == 1


def test_invalid_or_nonmatching_reproduction_is_not_persisted(tmp_path):
    registry, record = make_fixture()
    changed = ReproductionArtifact(**{
        **record.reproduction.__dict__, "payload": {"tampered": True},
    })
    registry.campaigns[record.run_id] = CampaignExecutionRecord(**{
        **record.__dict__, "reproduction": changed,
    })
    store = ResearchEventStore(tmp_path / "events.sqlite3")
    with pytest.raises(ValueError, match="validation failed"):
        record_reproduction_artifact(store, "session-1", registry, record.run_id)
    assert store.read_events("session-1") == []


def test_missing_campaign_run_is_rejected(tmp_path):
    registry, _ = make_fixture()
    store = ResearchEventStore(tmp_path / "events.sqlite3")
    with pytest.raises(KeyError, match="not registered"):
        record_reproduction_artifact(store, "session-1", registry, "missing")
