import sqlite3

from imia.authoritative_approval_reconciliation import reconcile_authoritative_approval
from imia.durable_approval_guard import DurableApprovalConsumptionGuard
from imia.research_event_store import ZERO_DIGEST, ResearchEventStore, event_digest

APPROVAL = "approval-authoritative"
DIGEST = "e" * 64
SIGNING_KEY = b"FI-017 test key material with 32+ bytes!!"


def authenticated_guard(tmp_path):
    return DurableApprovalConsumptionGuard(
        tmp_path / "approvals.sqlite3", receipt_signing_key=SIGNING_KEY,
        receipt_key_id="fi017-test-key", receipt_policy_version=1,
    )


def reconcile(guard, store):
    return reconcile_authoritative_approval(
        APPROVAL, guard=guard, event_store=store, session_id="session-1",
        required_policy_version=1,
    )


def test_empty_authoritative_stores_allow_only_no_observation_classification(tmp_path):
    guard = authenticated_guard(tmp_path)
    store = ResearchEventStore(tmp_path / "events.sqlite3")
    result = reconcile(guard, store)
    assert result["status"] == "NO_DURABLE_OBSERVATION"
    assert result["snapshot_assurance"] == "AUTHORITATIVE_READERS_COMPLETED_AND_VERIFIED"
    assert result["retry_authorized"] is False


def test_consumption_receipt_without_transition_stays_consumed(tmp_path):
    guard = authenticated_guard(tmp_path)
    guard.consume(
        APPROVAL, request_digest=DIGEST, consumer_id="tect", consumed_at=10.0
    )
    store = ResearchEventStore(tmp_path / "events.sqlite3")
    result = reconcile(guard, store)
    assert result["status"] == "CONSUMED_WITHOUT_TRANSITION"
    assert result["recommended_action"] == "KEEP_CONSUMED_REQUIRE_NEW_APPROVAL"


def test_unreadable_or_corrupt_event_history_never_becomes_absence(tmp_path):
    guard = authenticated_guard(tmp_path)
    store = ResearchEventStore(tmp_path / "events.sqlite3")
    connection = sqlite3.connect(store.database)
    connection.execute(
        "INSERT INTO research_events(session_id, sequence, event_json, event_digest) "
        "VALUES (?, ?, ?, ?)",
        ("session-1", 0, "{}", "0" * 64),
    )
    connection.commit()
    connection.close()
    result = reconcile(guard, store)
    assert result["status"] == "AUTHORITATIVE_READ_INTEGRITY_FAILURE"
    assert result["failed_source"] == "event_store"
    assert result["snapshot_assurance"] == "AUTHORITATIVE_READ_NOT_COMPLETED"
    assert result["retry_authorized"] is False
    assert result["storage_mutated"] is False


def test_guard_receipt_is_returned_only_after_integrity_checked_read(tmp_path):
    guard = authenticated_guard(tmp_path)
    guard.consume(
        APPROVAL, request_digest=DIGEST, consumer_id="tect", consumed_at=10.0
    )
    assert guard.verified_lookup(APPROVAL)["request_digest"] == DIGEST
    assert guard.verified_lookup("not-consumed") is None


def test_transition_without_consumption_is_quarantined(tmp_path):
    guard = authenticated_guard(tmp_path)
    store = ResearchEventStore(tmp_path / "events.sqlite3")
    event = {
        "sequence": 0,
        "event_type": "TECT_X_TRANSITION_RECORDED",
        "payload": {"approval_id": APPROVAL, "approval_request_digest": DIGEST},
        "previous_digest": ZERO_DIGEST,
    }
    event["event_digest"] = event_digest(event)
    store.append_event("session-1", event)
    result = reconcile(guard, store)
    assert result["status"] == "TERMINAL_WITHOUT_AUTHORIZATION_INTENT"
    assert result["recommended_action"] == "QUARANTINE_READ_ONLY"


def test_request_digest_disagreement_is_quarantined(tmp_path):
    guard = authenticated_guard(tmp_path)
    guard.consume(
        APPROVAL, request_digest=DIGEST, consumer_id="tect", consumed_at=10.0
    )
    store = ResearchEventStore(tmp_path / "events.sqlite3")
    _journal_event(store, "TECT_X_TRANSITION_AUTHORIZATION_REQUESTED", _intent())
    _journal_event(
        store, "TECT_X_TRANSITION_RECORDED",
        _terminal(digest="f" * 64), sequence=1,
    )
    result = reconcile(guard, store)
    assert result["status"] == "AUTHORIZATION_DIGEST_CONFLICT"
    assert result["recommended_action"] == "QUARANTINE_READ_ONLY"



def _journal_event(store, event_type, payload, sequence=None):
    history = store.read_events("session-1")
    event = {
        "sequence": len(history),
        "event_type": event_type,
        "payload": payload,
        "previous_digest": history[-1]["event_digest"] if history else ZERO_DIGEST,
    }
    event["event_digest"] = event_digest(event)
    store.append_event("session-1", event)
    return event


def _intent(approval_id=APPROVAL, record_id="intent-1", digest=DIGEST):
    return {
        "approval_id": approval_id,
        "record_id": record_id,
        "approval_request_digest": digest,
    }


def _terminal(approval_id=APPROVAL, supersedes="intent-1", digest=DIGEST):
    return {
        "approval_id": approval_id,
        "supersedes": supersedes,
        "approval_request_digest": digest,
    }


def test_intent_without_terminal_is_blocked_even_if_consumption_absent(tmp_path):
    guard = authenticated_guard(tmp_path)
    store = ResearchEventStore(tmp_path / "events.sqlite3")
    _journal_event(store, "TECT_X_TRANSITION_AUTHORIZATION_REQUESTED", _intent())
    result = reconcile(guard, store)
    assert result["status"] == "INTENT_WITHOUT_TERMINAL"
    assert result["recommended_action"] == "BLOCK_AND_REQUIRE_MANUAL_RECONCILIATION"
    assert result["retry_authorized"] is False


def test_matching_intent_transition_and_consumption_reconcile_consistently(tmp_path):
    guard = authenticated_guard(tmp_path)
    guard.consume(APPROVAL, request_digest=DIGEST, consumer_id="tect", consumed_at=10.0)
    store = ResearchEventStore(tmp_path / "events.sqlite3")
    _journal_event(store, "TECT_X_TRANSITION_AUTHORIZATION_REQUESTED", _intent())
    _journal_event(
        store, "TECT_X_TRANSITION_RECORDED",
        _terminal(), sequence=1,
    )
    result = reconcile(guard, store)
    assert result["status"] == "CONSISTENT_CONSUMPTION_AND_TRANSITION"
    assert result["intent_count"] == 1
    assert result["transition_count"] == 1


def test_duplicate_intents_are_quarantined(tmp_path):
    guard = authenticated_guard(tmp_path)
    store = ResearchEventStore(tmp_path / "events.sqlite3")
    _journal_event(store, "TECT_X_TRANSITION_AUTHORIZATION_REQUESTED", _intent())
    _journal_event(
        store, "TECT_X_TRANSITION_AUTHORIZATION_REQUESTED",
        _intent(record_id="intent-2"), sequence=1,
    )
    result = reconcile(guard, store)
    assert result["status"] == "DUPLICATE_AUTHORIZATION_INTENTS"
    assert result["recommended_action"] == "QUARANTINE_READ_ONLY"


def test_stale_terminal_supersedes_reference_is_quarantined(tmp_path):
    guard = authenticated_guard(tmp_path)
    guard.consume(APPROVAL, request_digest=DIGEST, consumer_id="tect", consumed_at=10.0)
    store = ResearchEventStore(tmp_path / "events.sqlite3")
    _journal_event(store, "TECT_X_TRANSITION_AUTHORIZATION_REQUESTED", _intent())
    _journal_event(
        store, "TECT_X_TRANSITION_RECORDED",
        _terminal(supersedes="older-intent"), sequence=1,
    )
    result = reconcile(guard, store)
    assert result["status"] == "STALE_OR_UNMATCHED_TRANSITION"
    assert result["retry_authorized"] is False


def test_failure_terminal_with_consumption_is_contradictory(tmp_path):
    guard = authenticated_guard(tmp_path)
    guard.consume(APPROVAL, request_digest=DIGEST, consumer_id="tect", consumed_at=10.0)
    store = ResearchEventStore(tmp_path / "events.sqlite3")
    _journal_event(store, "TECT_X_TRANSITION_AUTHORIZATION_REQUESTED", _intent())
    _journal_event(
        store, "TECT_X_TRANSITION_AUTHORIZATION_FAILED",
        _terminal(), sequence=1,
    )
    result = reconcile(guard, store)
    assert result["status"] == "FAILED_TERMINAL_CONTRADICTS_CONSUMPTION"
    assert result["recommended_action"] == "QUARANTINE_READ_ONLY"


def test_conflicting_transition_and_failure_terminals_are_quarantined(tmp_path):
    guard = authenticated_guard(tmp_path)
    store = ResearchEventStore(tmp_path / "events.sqlite3")
    _journal_event(store, "TECT_X_TRANSITION_AUTHORIZATION_REQUESTED", _intent())
    _journal_event(
        store, "TECT_X_TRANSITION_RECORDED",
        _terminal(), sequence=1,
    )
    _journal_event(
        store, "TECT_X_TRANSITION_AUTHORIZATION_FAILED",
        _terminal(), sequence=2,
    )
    result = reconcile(guard, store)
    assert result["status"] == "CONTRADICTORY_OR_DUPLICATE_TERMINALS"



def test_legacy_unauthed_consumption_receipt_is_not_treated_as_verified(tmp_path):
    legacy_guard = DurableApprovalConsumptionGuard(
        tmp_path / "approvals.sqlite3", receipt_policy_version=1,
    )
    legacy_guard.consume(
        APPROVAL, request_digest=DIGEST, consumer_id="tect", consumed_at=10.0
    )
    store = ResearchEventStore(tmp_path / "events.sqlite3")
    result = reconcile(legacy_guard, store)
    assert result["status"] == "UNAUTHENTICATED_CONSUMPTION_RECEIPT"
    assert result["recommended_action"] == "QUARANTINE_READ_ONLY"
    assert result["retry_authorized"] is False
    assert result["storage_mutated"] is False


def test_authenticated_receipt_is_explicitly_identified_in_result(tmp_path):
    guard = authenticated_guard(tmp_path)
    guard.consume(
        APPROVAL, request_digest=DIGEST, consumer_id="tect", consumed_at=10.0
    )
    store = ResearchEventStore(tmp_path / "events.sqlite3")
    result = reconcile(guard, store)
    assert result["consumption_verification"] == "AUTHENTICATED"
    assert result["consumption_verification_method"] == "HMAC-SHA256"



def test_approval_guard_database_unavailable_is_not_treated_as_absence(tmp_path):
    guard = authenticated_guard(tmp_path)
    store = ResearchEventStore(tmp_path / "events.sqlite3")
    guard.database.unlink()
    guard.database.mkdir()

    result = reconcile(guard, store)
    assert result["status"] == "AUTHORITATIVE_READ_UNAVAILABLE"
    assert result["failed_source"] == "approval_guard"
    assert result["snapshot_assurance"] == "AUTHORITATIVE_READ_NOT_COMPLETED"
    assert result["retry_authorized"] is False
    assert result["evidence_promoted"] is False
    assert result["storage_mutated"] is False


def test_event_store_database_unavailable_is_not_treated_as_absence(tmp_path):
    guard = authenticated_guard(tmp_path)
    store = ResearchEventStore(tmp_path / "events.sqlite3")
    store.database.unlink()
    store.database.mkdir()

    result = reconcile(guard, store)
    assert result["status"] == "AUTHORITATIVE_READ_UNAVAILABLE"
    assert result["failed_source"] == "event_store"
    assert result["snapshot_assurance"] == "AUTHORITATIVE_READ_NOT_COMPLETED"
    assert result["retry_authorized"] is False
    assert result["evidence_promoted"] is False
    assert result["storage_mutated"] is False



def test_stale_policy_snapshot_quarantines_before_any_event_store_read(tmp_path, monkeypatch):
    guard = DurableApprovalConsumptionGuard(
        tmp_path / "approvals.sqlite3",
        receipt_signing_key=SIGNING_KEY,
        receipt_key_id="fi020-test-key",
        receipt_policy_version=4,
    )
    store = ResearchEventStore(tmp_path / "events.sqlite3")

    def unexpected_read(_session_id):
        raise AssertionError("event history must not be read under stale policy")

    monkeypatch.setattr(store, "read_events", unexpected_read)
    result = reconcile_authoritative_approval(
        APPROVAL, guard=guard, event_store=store, session_id="session-1",
        required_policy_version=5,
    )
    assert result["status"] == "AUTHORITATIVE_POLICY_SNAPSHOT_STALE"
    assert result["failed_source"] == "approval_guard_policy"
    assert result["policy_version"] == 4
    assert result["required_policy_version"] == 5
    assert result["snapshot_assurance"] == "AUTHORITATIVE_POLICY_NOT_VERIFIED"
    assert result["retry_authorized"] is False
    assert result["evidence_promoted"] is False
    assert result["storage_mutated"] is False


def test_required_policy_version_without_snapshot_quarantines(tmp_path):
    guard = DurableApprovalConsumptionGuard(
        tmp_path / "approvals.sqlite3", receipt_signing_key=SIGNING_KEY,
        receipt_key_id="fi017-test-key",
    )
    store = ResearchEventStore(tmp_path / "events.sqlite3")
    result = reconcile_authoritative_approval(
        APPROVAL, guard=guard, event_store=store, session_id="session-1",
        required_policy_version=5,
    )
    assert result["status"] == "AUTHORITATIVE_POLICY_VERSION_UNAVAILABLE"
    assert result["snapshot_assurance"] == "AUTHORITATIVE_POLICY_NOT_VERIFIED"
    assert result["retry_authorized"] is False
    assert result["evidence_promoted"] is False
    assert result["storage_mutated"] is False
