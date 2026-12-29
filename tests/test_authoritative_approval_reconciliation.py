import pytest

from imia.authoritative_approval_reconciliation import reconcile_authoritative_approval
from imia.durable_approval_guard import DurableApprovalConsumptionGuard
from imia.research_event_store import ResearchEventStore

APPROVAL = "approval-authoritative"
DIGEST = "e" * 64


def reconcile(guard, store):
    return reconcile_authoritative_approval(
        APPROVAL, guard=guard, event_store=store, session_id="session-1"
    )


def test_empty_authoritative_stores_allow_only_no_observation_classification(tmp_path):
    guard = DurableApprovalConsumptionGuard(tmp_path / "approvals.sqlite3")
    store = ResearchEventStore(tmp_path / "events.sqlite3")
    result = reconcile(guard, store)
    assert result["status"] == "NO_DURABLE_OBSERVATION"
    assert result["snapshot_assurance"] == "AUTHORITATIVE_READERS_COMPLETED_AND_VERIFIED"
    assert result["retry_authorized"] is False


def test_consumption_receipt_without_transition_stays_consumed(tmp_path):
    guard = DurableApprovalConsumptionGuard(tmp_path / "approvals.sqlite3")
    guard.consume(
        APPROVAL, request_digest=DIGEST, consumer_id="tect", consumed_at=10.0
    )
    store = ResearchEventStore(tmp_path / "events.sqlite3")
    result = reconcile(guard, store)
    assert result["status"] == "CONSUMED_WITHOUT_TRANSITION"
    assert result["recommended_action"] == "KEEP_CONSUMED_REQUIRE_NEW_APPROVAL"


def test_unreadable_or_corrupt_event_history_never_becomes_absence(tmp_path):
    guard = DurableApprovalConsumptionGuard(tmp_path / "approvals.sqlite3")
    store = ResearchEventStore(tmp_path / "events.sqlite3")
    store._connect().close()
    # A valid empty store returns an empty history; inject a read failure instead.
    def fail_read(_session_id):
        raise RuntimeError("authoritative read failed")
    store.read_events = fail_read
    with pytest.raises(RuntimeError, match="authoritative read failed"):
        reconcile(guard, store)


def test_guard_receipt_is_returned_only_after_integrity_checked_read(tmp_path):
    guard = DurableApprovalConsumptionGuard(tmp_path / "approvals.sqlite3")
    guard.consume(
        APPROVAL, request_digest=DIGEST, consumer_id="tect", consumed_at=10.0
    )
    assert guard.verified_lookup(APPROVAL)["request_digest"] == DIGEST
    assert guard.verified_lookup("not-consumed") is None
