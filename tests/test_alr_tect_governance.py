import pytest
from imia.alr_assurance_contract import canonical_digest
from imia.alr_tect_governance import ALRTECTGovernanceError, record_tect_transition_receipt
from imia.research_event_store import ResearchEventStore

def _inputs():
    transition = {"transition_id":"tr-1","claim_id":"claim-1","from_state":"UNDER_REVIEW",
                  "to_state":"SUPPORTED","tect_event_digest":"a"*64,
                  "registry_state_digest":"b"*64,"commit_sha":"c"*40}
    approval = {"approval_id":"ap-1","transition_digest":canonical_digest(transition),
                "approver_id":"principal-1","decision":"APPROVED",
                "rationale_digest":"d"*64}
    return transition, approval

def test_records_approved_transition_receipt(tmp_path):
    store = ResearchEventStore(tmp_path / "events.sqlite")
    transition, approval = _inputs()
    result = record_tect_transition_receipt(store=store, session_id="s1",
        transition=transition, approval=approval, reviewer_id="reviewer-2")
    assert result["status"] == "RECORDED"
    assert store.verify("s1")["event_count"] == 1

def test_denies_unapproved_and_self_approved(tmp_path):
    store = ResearchEventStore(tmp_path / "events.sqlite")
    transition, approval = _inputs()
    approval["decision"] = "PENDING"
    with pytest.raises(ALRTECTGovernanceError):
        record_tect_transition_receipt(store=store, session_id="s1",
            transition=transition, approval=approval, reviewer_id="reviewer-2")
    transition, approval = _inputs()
    with pytest.raises(ALRTECTGovernanceError):
        record_tect_transition_receipt(store=store, session_id="s1",
            transition=transition, approval=approval, reviewer_id="principal-1")

def test_exact_retry_is_idempotent_and_collision_rejected(tmp_path):
    store = ResearchEventStore(tmp_path / "events.sqlite")
    transition, approval = _inputs()
    kwargs = dict(store=store, session_id="s1", transition=transition,
                  approval=approval, reviewer_id="reviewer-2")
    assert record_tect_transition_receipt(**kwargs)["status"] == "RECORDED"
    assert record_tect_transition_receipt(**kwargs)["status"] == "ALREADY_RECORDED"
    changed = dict(transition, to_state="REJECTED")
    approval2 = dict(approval, transition_digest=canonical_digest(changed))
    with pytest.raises(ALRTECTGovernanceError):
        record_tect_transition_receipt(store=store, session_id="s1",
            transition=changed, approval=approval2, reviewer_id="reviewer-2")
