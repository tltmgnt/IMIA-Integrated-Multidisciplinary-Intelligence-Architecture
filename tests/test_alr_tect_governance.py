import pytest

from imia.alr_assurance_contract import canonical_digest
from imia.alr_tect_governance import ALRTECTGovernanceError, record_tect_transition_receipt
from imia.research_event_store import ResearchEventStore


def _inputs():
    transition = {
        "transition_id": "tr-1",
        "claim_id": "claim-1",
        "from_state": "UNDER_REVIEW",
        "to_state": "SUPPORTED",
        "tect_event_digest": "a" * 64,
        "registry_state_digest": "b" * 64,
        "commit_sha": "c" * 40,
    }
    approval = {
        "approval_id": "ap-1",
        "transition_digest": canonical_digest(transition),
        "approver_id": "principal-1",
        "decision": "APPROVED",
        "rationale_digest": "d" * 64,
    }
    return transition, approval


def _record(store, transition, approval, reviewer="reviewer-2"):
    return record_tect_transition_receipt(
        store=store, session_id="s1", transition=transition,
        approval=approval, reviewer_id=reviewer,
    )


def test_records_approved_transition_receipt_and_preserves_authority(tmp_path):
    store = ResearchEventStore(tmp_path / "events.sqlite")
    transition, approval = _inputs()
    result = _record(store, transition, approval)
    assert result["status"] == "RECORDED"
    event = store.read_events("s1")[0]
    assert event["payload"]["governance_authority"] == "TECT_X_UPSTREAM"
    assert event["payload"]["evidence_promotion"] == "NOT_PERFORMED_BY_ALR"
    assert event["payload"]["scientific_truth_established"] is False
    assert store.verify("s1")["event_count"] == 1


@pytest.mark.parametrize("field,value", [
    ("from_state", []),
    ("to_state", {"invalid": "state"}),
    ("commit_sha", "not-a-commit"),
    ("tect_event_digest", "A" * 64),
])
def test_rejects_malformed_transition_fields(tmp_path, field, value):
    store = ResearchEventStore(tmp_path / "events.sqlite")
    transition, approval = _inputs()
    transition[field] = value
    approval["transition_digest"] = canonical_digest(transition)
    with pytest.raises((ALRTECTGovernanceError, ValueError, TypeError)):
        _record(store, transition, approval)


def test_denies_unapproved_and_self_approved(tmp_path):
    store = ResearchEventStore(tmp_path / "events.sqlite")
    transition, approval = _inputs()
    approval["decision"] = "PENDING"
    with pytest.raises(ALRTECTGovernanceError):
        _record(store, transition, approval)
    transition, approval = _inputs()
    with pytest.raises(ALRTECTGovernanceError):
        _record(store, transition, approval, reviewer="principal-1")
    assert store.read_events("s1") == []


def test_approval_must_bind_exact_transition_and_rationale_digest(tmp_path):
    store = ResearchEventStore(tmp_path / "events.sqlite")
    transition, approval = _inputs()
    approval["transition_digest"] = "e" * 64
    with pytest.raises(ALRTECTGovernanceError, match="exact transition"):
        _record(store, transition, approval)
    transition, approval = _inputs()
    approval["rationale_digest"] = "invalid"
    with pytest.raises(ValueError):
        _record(store, transition, approval)


def test_exact_retry_is_idempotent_but_changed_approval_is_collision(tmp_path):
    store = ResearchEventStore(tmp_path / "events.sqlite")
    transition, approval = _inputs()
    assert _record(store, transition, approval)["status"] == "RECORDED"
    assert _record(store, transition, approval)["status"] == "ALREADY_RECORDED"
    changed_approval = dict(approval, approval_id="ap-2")
    with pytest.raises(ALRTECTGovernanceError, match="collision"):
        _record(store, transition, changed_approval)
    changed = dict(transition, to_state="REJECTED")
    approval2 = dict(approval, transition_digest=canonical_digest(changed))
    with pytest.raises(ALRTECTGovernanceError, match="collision"):
        _record(store, changed, approval2)
    assert store.verify("s1")["event_count"] == 1


def test_different_transition_id_is_a_distinct_receipt(tmp_path):
    store = ResearchEventStore(tmp_path / "events.sqlite")
    transition, approval = _inputs()
    _record(store, transition, approval)
    second = dict(transition, transition_id="tr-2", from_state="SUPPORTED",
                  to_state="REPRODUCED")
    approval2 = dict(approval, approval_id="ap-2",
                     transition_digest=canonical_digest(second))
    assert _record(store, second, approval2)["status"] == "RECORDED"
    assert store.verify("s1")["event_count"] == 2
