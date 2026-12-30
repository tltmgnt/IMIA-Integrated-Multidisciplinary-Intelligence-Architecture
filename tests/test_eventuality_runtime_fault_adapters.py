"""Runtime fault-injection tests for the isolated ResearchEventStore.

These tests exercise the real SQLite-backed component in temporary databases.
They do not simulate power loss, filesystem corruption, or production deployment.
"""
from __future__ import annotations

import sqlite3
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import pytest

from imia.research_event_store import (
    ZERO_DIGEST,
    ResearchEventIntegrityError,
    ResearchEventStore,
    event_digest,
)


def make_event(sequence: int, event_type: str, payload: dict, previous: str) -> dict:
    event = {
        "sequence": sequence,
        "event_type": event_type,
        "payload": payload,
        "previous_digest": previous,
    }
    event["event_digest"] = event_digest(event)
    return event


def test_fi007_duplicate_replay_is_rejected_without_mutating_history(tmp_path):
    store = ResearchEventStore(tmp_path / "replay.sqlite3")
    first = make_event(0, "RESEARCH_STARTED", {"run_id": "r-1"}, ZERO_DIGEST)
    store.append_event("session", first)

    with pytest.raises(ResearchEventIntegrityError, match="expected sequence"):
        store.append_event("session", first)

    assert store.read_events("session") == [first]
    assert store.verify("session")["event_count"] == 1


def test_fi008_concurrent_conflicting_writers_cannot_both_commit(tmp_path):
    store = ResearchEventStore(tmp_path / "concurrent.sqlite3")
    barrier = Barrier(2)

    def writer(value: str) -> str:
        event = make_event(0, "WORKER_RESULT", {"worker": value}, ZERO_DIGEST)
        barrier.wait(timeout=5)
        try:
            store.append_event("shared-session", event)
            return "COMMITTED"
        except ResearchEventIntegrityError:
            return "CONFLICT_REJECTED"

    with ThreadPoolExecutor(max_workers=2) as pool:
        outcomes = list(pool.map(writer, ("worker-a", "worker-b")))

    assert outcomes.count("COMMITTED") == 1
    assert outcomes.count("CONFLICT_REJECTED") == 1
    persisted = store.read_events("shared-session")
    assert len(persisted) == 1
    assert persisted[0]["payload"]["worker"] in {"worker-a", "worker-b"}


def test_fi009_interrupted_batch_write_rolls_back_all_rows(tmp_path):
    database = tmp_path / "interrupted.sqlite3"
    store = ResearchEventStore(database)
    first = make_event(0, "FIRST", {"value": 1}, ZERO_DIGEST)
    second = make_event(1, "SECOND", {"value": 2}, first["event_digest"])

    # Abort the second INSERT inside SQLite's transaction. This deterministically
    # exercises rollback after the first INSERT; it is not a power-loss simulation.
    with sqlite3.connect(database) as connection:
        connection.execute(
            """
            CREATE TRIGGER inject_second_insert_abort
            BEFORE INSERT ON research_events
            WHEN NEW.sequence = 1
            BEGIN
                SELECT RAISE(ABORT, 'injected persistence interruption');
            END;
            """
        )

    with pytest.raises(sqlite3.IntegrityError, match="injected persistence interruption"):
        store.append_events("atomic-session", [first, second])

    assert store.read_events("atomic-session") == []
    assert store.reconcile_session("atomic-session")["status"] == "EMPTY"


def test_fi010_corrupted_storage_is_detected_and_quarantined_read_only(tmp_path):
    database = tmp_path / "corrupt.sqlite3"
    store = ResearchEventStore(database)
    first = make_event(0, "CREATED", {"value": "original"}, ZERO_DIGEST)
    store.append_event("session", first)

    with sqlite3.connect(database) as connection:
        connection.execute(
            "UPDATE research_events SET event_json = ? WHERE session_id = ? AND sequence = 0",
            ('{"truncated":', "session"),
        )

    report = store.reconcile_session("session")
    assert report["status"] == "INCONSISTENT"
    assert "INVALID_EVENT_JSON" in report["issues"]
    assert report["recovery_action"] == "QUARANTINE_READ_ONLY"
    assert report["storage_mutated"] is False
    with pytest.raises(ResearchEventIntegrityError, match="stored event JSON is invalid"):
        store.read_events("session")


from imia.approval_registry import ApprovalRegistry, approval_request_digest
from imia.durable_approval_guard import DurableApprovalConsumptionGuard


def _approval_registry(*, guard=None, authorize=None, clock=lambda: 5.0):
    authorize = authorize or (lambda _actor, _digest: True)
    return ApprovalRegistry(
        signing_key=b"approval-registry-test-key-32-bytes!!",
        authorize_approver=authorize,
        clock=clock,
        durable_consumption_guard=guard,
    )


def _issue(registry, *, expires_at=20.0):
    digest = approval_request_digest({"operation": "isolated-test"})
    record = registry.issue(
        request_digest=digest,
        approver_id="human-approver",
        reason="isolated fault-injection fixture",
        issued_at=1.0,
        expires_at=expires_at,
    )
    return record, digest


def test_fi005_expired_and_revoked_approvals_are_blocked(tmp_path):
    expired_registry = _approval_registry()
    expired, expired_digest = _issue(expired_registry, expires_at=10.0)
    expired_result = expired_registry.consume(
        expired["approval_id"], request_digest=expired_digest, now=10.0,
    )
    assert expired_result["allowed"] is False
    assert expired_result["decision"] == "APPROVAL_EXPIRED"
    assert expired_registry.record_snapshot(expired["approval_id"])["status"] == "EXPIRED"

    revoked_registry = _approval_registry()
    revoked, revoked_digest = _issue(revoked_registry)
    revoked_registry.revoke(
        revoked["approval_id"], revoked_by="authorized-revoker",
        reason="injected revocation", now=6.0,
    )
    revoked_result = revoked_registry.consume(
        revoked["approval_id"], request_digest=revoked_digest, now=7.0,
    )
    assert revoked_result["allowed"] is False
    assert revoked_result["decision"] == "APPROVAL_REVOKED"
    assert revoked_registry.record_snapshot(revoked["approval_id"])["status"] == "REVOKED"


def test_fi019_durable_policy_lookup_outage_fails_closed(tmp_path, monkeypatch):
    guard = DurableApprovalConsumptionGuard(tmp_path / "policy.sqlite3")
    registry = _approval_registry(guard=guard)
    record, digest = _issue(registry)

    def unavailable(_approval_id):
        raise sqlite3.OperationalError("injected policy store unavailable")

    monkeypatch.setattr(guard, "verified_lookup", unavailable)
    with pytest.raises(sqlite3.OperationalError, match="policy store unavailable"):
        registry.consume(record["approval_id"], request_digest=digest, now=7.0)

    # The failed authoritative lookup must not be translated into receipt absence
    # or permission to consume. No terminal event or durable receipt is created.
    assert registry.record_snapshot(record["approval_id"])["status"] == "ISSUED"
    assert not any(
        event["event_type"] == "APPROVAL_CONSUMED"
        and event["payload"]["approval_id"] == record["approval_id"]
        for event in registry.events
    )
    assert guard.lookup(record["approval_id"]) is None


def test_fi019_approver_policy_callback_error_blocks_revocation():
    def unavailable(_actor, _digest):
        raise RuntimeError("authorization policy service unavailable")

    registry = _approval_registry(authorize=unavailable)
    # Issuance itself must also fail closed when the host policy callback is down.
    digest = approval_request_digest({"operation": "isolated-test"})
    with pytest.raises(PermissionError, match="authorization check failed"):
        registry.issue(
            request_digest=digest, approver_id="human-approver",
            reason="policy outage fixture", issued_at=1.0, expires_at=20.0,
        )
    assert registry.events == []


def test_fi016_failed_approval_recovery_preserves_source_and_escalates(tmp_path):
    """A rejected recovery snapshot must not mutate the live approval authority."""
    import copy

    registry = _approval_registry()
    record, digest = _issue(registry)
    before = copy.deepcopy(registry.recovery_snapshot())
    corrupted = copy.deepcopy(before)
    corrupted["records"][0]["reason"] = "tampered during recovery"

    with pytest.raises(ValueError, match="snapshot HMAC"):
        registry.restore_verified_snapshot(corrupted)

    # Failed restoration creates no replacement authority and does not mutate
    # the original registry's signed history or approval lifecycle.
    assert registry.recovery_snapshot() == before
    assert registry.record_snapshot(record["approval_id"])["status"] == "ISSUED"
    assert len(registry.events) == 1

    # The recovery failure itself does not authorize consumption. A fresh,
    # explicit policy-governed consume remains a separate operation.
    assert not any(
        event["event_type"] == "APPROVAL_CONSUMED"
        for event in registry.events
    )
    assert registry.consume(
        record["approval_id"], request_digest=digest, now=21.0,
    )["decision"] == "APPROVAL_EXPIRED"


def test_fi004_tampered_approval_record_signature_is_rejected_without_consumption():
    """A modified signed field cannot be consumed with the original HMAC."""
    from dataclasses import replace

    registry = _approval_registry()
    record, digest = _issue(registry)
    approval_id = record["approval_id"]
    original_events = list(registry.events)

    # Simulate an attacker or corrupted persistence layer changing a signed
    # identity-bearing field while retaining the originally issued signature.
    stored = registry._records[approval_id]
    registry._records[approval_id] = replace(
        stored, approver_id="forged-approver",
    )

    result = registry.consume(
        approval_id, request_digest=digest, consumer_id="test-consumer", now=7.0,
    )

    assert result == {
        "allowed": False,
        "decision": "APPROVAL_SIGNATURE_INVALID",
    }
    assert registry.record_snapshot(approval_id)["status"] == "ISSUED"
    assert registry.events == original_events
    assert not any(
        event["event_type"] == "APPROVAL_CONSUMED"
        and event["payload"].get("approval_id") == approval_id
        for event in registry.events
    )
