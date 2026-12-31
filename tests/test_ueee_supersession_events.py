import pytest

from imia.replay_execution import ResearchEventStore
from imia.ueee_supersession_events import (
    SupersessionEvidenceError,
    get_supersession_lineage,
    supersede_evidence,
)

CONTEXT = {
    "experiment_id": "exp-e096",
    "source_component": "test",
    "source_commit": "a" * 40,
}


def _supersede(store, **overrides):
    values = {
        "store": store,
        "session_id": "session",
        "context": CONTEXT,
        "superseded_evidence_id": "evidence-v1",
        "superseding_evidence_id": "evidence-v2",
        "reason": "corrected source capture",
        "affected_claim_ids": ["claim-a"],
        "declared_scope_claim_ids": ["claim-a", "claim-b"],
    }
    values.update(overrides)
    return supersede_evidence(**values)


def test_e096_appends_successor_and_invalidates_only_declared_affected_claims(tmp_path):
    store = ResearchEventStore(tmp_path / "events.sqlite")
    event = _supersede(store)
    payload = event["payload"]
    assert payload["disposition"] == "SUPERSEDED"
    assert payload["invalidated_claim_ids"] == ["claim-a"]
    assert payload["unaffected_in_scope_claim_ids"] == ["claim-b"]
    assert payload["historical_record_retained"] is True
    assert payload["artifact_deletion"] == "NONE"
    assert payload["evidence_promotion"] == "NOT_AUTHORIZED"
    assert payload["claim_state_transition"] == "NONE"
    assert event["idempotent_replay"] is False


def test_e096_preserves_historical_lineage_and_is_idempotent(tmp_path):
    store = ResearchEventStore(tmp_path / "events.sqlite")
    first = _supersede(store)
    second = _supersede(store)
    lineage = get_supersession_lineage(store, "session")
    assert len(lineage) == 1
    assert lineage[0]["event_digest"] == first["event_digest"]
    assert second["idempotent_replay"] is True


def test_e096_rejects_claim_invalidation_outside_declared_scope(tmp_path):
    store = ResearchEventStore(tmp_path / "events.sqlite")
    with pytest.raises(SupersessionEvidenceError, match="subset"):
        _supersede(store, affected_claim_ids=["claim-a", "claim-outside"])


def test_e096_rejects_self_supersession(tmp_path):
    store = ResearchEventStore(tmp_path / "events.sqlite")
    with pytest.raises(SupersessionEvidenceError, match="cycle"):
        _supersede(store, superseding_evidence_id="evidence-v1")


def test_e096_rejects_cycle_across_existing_lineage(tmp_path):
    store = ResearchEventStore(tmp_path / "events.sqlite")
    _supersede(store, superseded_evidence_id="evidence-v1", superseding_evidence_id="evidence-v2")
    with pytest.raises(SupersessionEvidenceError, match="cycle"):
        _supersede(
            store,
            superseded_evidence_id="evidence-v2",
            superseding_evidence_id="evidence-v1",
        )


def test_e096_rejects_conflicting_successor_for_same_evidence(tmp_path):
    store = ResearchEventStore(tmp_path / "events.sqlite")
    _supersede(store)
    with pytest.raises(SupersessionEvidenceError, match="different superseding"):
        _supersede(store, superseding_evidence_id="evidence-v3")


def test_e096_requires_full_source_commit_and_reason(tmp_path):
    store = ResearchEventStore(tmp_path / "events.sqlite")
    with pytest.raises(SupersessionEvidenceError):
        _supersede(store, context={**CONTEXT, "source_commit": "bad"})
    with pytest.raises(SupersessionEvidenceError):
        _supersede(store, reason=" ")


def test_e096_scope_is_explicit_and_empty_scope_rejected(tmp_path):
    store = ResearchEventStore(tmp_path / "events.sqlite")
    with pytest.raises(SupersessionEvidenceError):
        _supersede(store, affected_claim_ids=[], declared_scope_claim_ids=[])
