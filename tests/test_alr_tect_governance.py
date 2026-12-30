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
        store=store,
        session_id="s1",
        transition=transition,
        approval=approval,
        reviewer_id=reviewer,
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


@pytest.mark.parametrize(
    "field,value",
    [
        ("from_state", []),
        ("to_state", {"invalid": "state"}),
        ("commit_sha", "not-a-commit"),
        ("tect_event_digest", "A" * 64),
    ],
)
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
    approval["decision"] = []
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
    second = dict(
        transition, transition_id="tr-2", from_state="SUPPORTED", to_state="REPRODUCED"
    )
    approval2 = dict(
        approval, approval_id="ap-2", transition_digest=canonical_digest(second)
    )
    assert _record(store, second, approval2)["status"] == "RECORDED"
    assert store.verify("s1")["event_count"] == 2


def test_concurrent_identical_append_is_idempotent(tmp_path):
    from imia.research_event_store import ResearchEventIntegrityError

    class ConcurrentAppendStore(ResearchEventStore):
        def append_event(self, session_id, event):
            super().append_event(session_id, event)
            raise ResearchEventIntegrityError("simulated concurrent identical append")

    store = ConcurrentAppendStore(tmp_path / "events.sqlite")
    transition, approval = _inputs()
    result = _record(store, transition, approval)
    assert result["status"] == "ALREADY_RECORDED"
    assert store.verify("s1")["event_count"] == 1


def test_append_failure_does_not_report_receipt_success(tmp_path):
    class FailingAppendStore(ResearchEventStore):
        def append_event(self, _session_id, _event):
            raise OSError("simulated durable-store failure")

    store = FailingAppendStore(tmp_path / "events.sqlite")
    transition, approval = _inputs()
    with pytest.raises(OSError, match="durable-store failure"):
        _record(store, transition, approval)
    assert store.read_events("s1") == []


def test_post_append_verification_failure_preserves_receipt_for_retry(tmp_path):
    class VerifyOnceFailingStore(ResearchEventStore):
        fail_verification = True

        def verify(self, session_id):
            if self.fail_verification:
                self.fail_verification = False
                raise OSError("simulated post-append verification interruption")
            return super().verify(session_id)

    store = VerifyOnceFailingStore(tmp_path / "events.sqlite")
    transition, approval = _inputs()
    with pytest.raises(OSError, match="post-append verification"):
        _record(store, transition, approval)
    assert store.read_events("s1")[0]["payload"]["transition_id"] == "tr-1"
    assert _record(store, transition, approval)["status"] == "ALREADY_RECORDED"
    assert store.verify("s1")["event_count"] == 1


def test_invalid_session_and_reviewer_are_rejected_before_append(tmp_path):
    store = ResearchEventStore(tmp_path / "events.sqlite")
    transition, approval = _inputs()
    with pytest.raises(ValueError, match="session_id"):
        record_tect_transition_receipt(
            store=store,
            session_id=" ",
            transition=transition,
            approval=approval,
            reviewer_id="reviewer-2",
        )
    with pytest.raises(ValueError, match="reviewer_id"):
        record_tect_transition_receipt(
            store=store,
            session_id="s1",
            transition=transition,
            approval=approval,
            reviewer_id=" ",
        )
    assert store.read_events("s1") == []


def test_duplicate_transition_receipts_are_rejected():
    from imia.alr_tect_governance import _receipt_for_transition

    history = [
        {
            "payload": {
                "transition_id": "tr-1",
                "transition_digest": "a" * 64,
                "approval_digest": "b" * 64,
                "reviewer_id": "reviewer-2",
            },
            "event_digest": "c" * 64,
        },
        {
            "payload": {
                "transition_id": "tr-1",
                "transition_digest": "a" * 64,
                "approval_digest": "b" * 64,
                "reviewer_id": "reviewer-2",
            },
            "event_digest": "d" * 64,
        },
    ]
    with pytest.raises(ALRTECTGovernanceError, match="duplicate receipts"):
        _receipt_for_transition(
            history,
            transition_id="tr-1",
            transition_digest="a" * 64,
            approval_digest="b" * 64,
            reviewer_id="reviewer-2",
        )
