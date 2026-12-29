from concurrent.futures import ThreadPoolExecutor  # noqa: I001
import sqlite3
import pytest

from imia.approval_registry import ApprovalRegistry, approval_request_digest
from imia.durable_approval_guard import DurableApprovalConsumptionGuard


KEY = b"test-signing-key-that-is-at-least-32-bytes-long"
REQUEST_DIGEST = approval_request_digest({"action": "promote", "claim": "c-1"})


def _issued_snapshot():
    registry = ApprovalRegistry(
        signing_key=KEY,
        authorize_approver=lambda *_: True,
        clock=lambda: 100.0,
    )
    issued = registry.issue(
        request_digest=REQUEST_DIGEST,
        approver_id="reviewer",
        reason="approved",
        issued_at=100.0,
        expires_at=200.0,
    )
    return issued["approval_id"], registry.recovery_snapshot()


def test_separate_restored_registries_share_one_durable_consumption(tmp_path):
    approval_id, snapshot = _issued_snapshot()
    guard_path = tmp_path / "durable-approval.sqlite3"
    guard_a = DurableApprovalConsumptionGuard(guard_path)
    guard_b = DurableApprovalConsumptionGuard(guard_path)
    registries = [
        ApprovalRegistry.from_recovery_snapshot(
            snapshot,
            signing_key=KEY,
            authorize_approver=lambda *_: True,
            clock=lambda: 120.0,
            durable_consumption_guard=guard_a,
        ),
        ApprovalRegistry.from_recovery_snapshot(
            snapshot,
            signing_key=KEY,
            authorize_approver=lambda *_: True,
            clock=lambda: 120.0,
            durable_consumption_guard=guard_b,
        ),
    ]

    def consume(registry):
        return registry.consume(
            approval_id, request_digest=REQUEST_DIGEST, consumer_id="tect",
        )

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(consume, registries))

    assert sum(result["allowed"] is True for result in results) == 1
    assert sum(result["decision"] == "APPROVAL_ALREADY_CONSUMED"
               for result in results) == 1


def test_durable_consumption_remains_terminal_after_registry_restart(tmp_path):
    approval_id, snapshot = _issued_snapshot()
    path = tmp_path / "durable-approval.sqlite3"
    guard = DurableApprovalConsumptionGuard(path)
    first = ApprovalRegistry.from_recovery_snapshot(
        snapshot, signing_key=KEY, authorize_approver=lambda *_: True,
        clock=lambda: 120.0, durable_consumption_guard=guard,
    )
    assert first.consume(
        approval_id, request_digest=REQUEST_DIGEST, consumer_id="tect",
    )["allowed"] is True

    restarted = ApprovalRegistry.from_recovery_snapshot(
        snapshot, signing_key=KEY, authorize_approver=lambda *_: True,
        clock=lambda: 121.0,
        durable_consumption_guard=DurableApprovalConsumptionGuard(path),
    )
    denied = restarted.consume(
        approval_id, request_digest=REQUEST_DIGEST, consumer_id="tect",
    )
    assert denied["allowed"] is False
    assert denied["decision"] == "APPROVAL_ALREADY_CONSUMED"


def test_fault_after_durable_commit_before_memory_update_is_fail_closed(tmp_path, monkeypatch):
    approval_id, snapshot = _issued_snapshot()
    path = tmp_path / "durable-approval.sqlite3"
    guard = DurableApprovalConsumptionGuard(path)
    registry = ApprovalRegistry.from_recovery_snapshot(
        snapshot, signing_key=KEY, authorize_approver=lambda *_: True,
        clock=lambda: 120.0, durable_consumption_guard=guard,
    )
    original_consume = guard.consume

    def commit_then_crash(*args, **kwargs):
        original_consume(*args, **kwargs)
        raise RuntimeError("injected process interruption after SQLite commit")

    monkeypatch.setattr(guard, "consume", commit_then_crash)
    try:
        registry.consume(
            approval_id, request_digest=REQUEST_DIGEST, consumer_id="tect",
        )
    except RuntimeError as exc:
        assert "injected process interruption" in str(exc)
    else:
        raise AssertionError("fault injection did not interrupt consumption")

    # Durable authority has consumed the approval, but this process's projection
    # did not reach its in-memory update. This mismatch must never enable reuse.
    assert registry.record_snapshot(approval_id)["status"] == "ISSUED"
    assert guard.verified_lookup(approval_id)["request_digest"] == REQUEST_DIGEST

    restarted = ApprovalRegistry.from_recovery_snapshot(
        snapshot, signing_key=KEY, authorize_approver=lambda *_: True,
        clock=lambda: 121.0,
        durable_consumption_guard=DurableApprovalConsumptionGuard(path),
    )
    denied = restarted.consume(
        approval_id, request_digest=REQUEST_DIGEST, consumer_id="tect",
    )
    assert denied["allowed"] is False
    assert denied["decision"] == "APPROVAL_ALREADY_CONSUMED"


def test_fault_before_durable_commit_leaves_approval_retryable(tmp_path, monkeypatch):
    approval_id, snapshot = _issued_snapshot()
    guard_path = tmp_path / "durable-approval.sqlite3"
    guard = DurableApprovalConsumptionGuard(guard_path)
    registry = ApprovalRegistry.from_recovery_snapshot(
        snapshot, signing_key=KEY, authorize_approver=lambda *_: True,
        clock=lambda: 120.0, durable_consumption_guard=guard,
    )

    def fail_before_commit(*_args, **_kwargs):
        raise RuntimeError("injected failure before SQLite commit")

    monkeypatch.setattr(guard, "consume", fail_before_commit)
    try:
        registry.consume(
            approval_id, request_digest=REQUEST_DIGEST, consumer_id="tect",
        )
    except RuntimeError as exc:
        assert "before SQLite commit" in str(exc)
    else:
        raise AssertionError("fault injection did not interrupt consumption")

    assert guard.verified_lookup(approval_id) is None
    assert registry.record_snapshot(approval_id)["status"] == "ISSUED"

    # A new process with the same verified issuance snapshot can safely consume
    # because authoritative durable storage proves no consumption was committed.
    # Model a process restart with a fresh guard object. Reusing the original
    # object would retain the monkeypatched failure and would not test SQLite recovery.
    recovered_guard = DurableApprovalConsumptionGuard(guard_path)
    assert recovered_guard.verified_lookup(approval_id) is None
    restarted = ApprovalRegistry.from_recovery_snapshot(
        snapshot, signing_key=KEY, authorize_approver=lambda *_: True,
        clock=lambda: 121.0, durable_consumption_guard=recovered_guard,
    )
    result = restarted.consume(
        approval_id, request_digest=REQUEST_DIGEST, consumer_id="tect",
    )
    assert result["allowed"] is True



def test_reconciliation_reports_post_commit_projection_gap_without_mutation(tmp_path, monkeypatch):
    approval_id, snapshot = _issued_snapshot()
    guard = DurableApprovalConsumptionGuard(tmp_path / "guard.sqlite3")
    registry = ApprovalRegistry.from_recovery_snapshot(
        snapshot, signing_key=KEY, authorize_approver=lambda *_: True,
        clock=lambda: 120.0, durable_consumption_guard=guard,
    )
    original_consume = guard.consume

    def commit_then_interrupt(*args, **kwargs):
        original_consume(*args, **kwargs)
        raise RuntimeError("interrupted after durable commit")

    monkeypatch.setattr(guard, "consume", commit_then_interrupt)
    try:
        registry.consume(approval_id, request_digest=REQUEST_DIGEST, consumer_id="tect")
    except RuntimeError:
        pass
    else:
        raise AssertionError("fault injection did not interrupt consumption")

    before = registry.recovery_snapshot()
    result = registry.reconcile_durable_consumption(approval_id)
    after = registry.recovery_snapshot()
    assert result["status"] == "DURABLE_CONSUMPTION_AHEAD_OF_REGISTRY"
    assert result["durable_receipt"]["consumer_id"] == "tect"
    assert before == after
    assert registry.record_snapshot(approval_id)["status"] == "ISSUED"


def test_reconciliation_accepts_matching_durable_and_audit_records(tmp_path):
    approval_id, snapshot = _issued_snapshot()
    guard = DurableApprovalConsumptionGuard(tmp_path / "guard.sqlite3")
    registry = ApprovalRegistry.from_recovery_snapshot(
        snapshot, signing_key=KEY, authorize_approver=lambda *_: True,
        clock=lambda: 120.0, durable_consumption_guard=guard,
    )
    assert registry.consume(
        approval_id, request_digest=REQUEST_DIGEST, consumer_id="tect",
    )["allowed"] is True
    assert registry.reconcile_durable_consumption(approval_id)["status"] == "ALREADY_CONSISTENT"


def test_reconciliation_distinguishes_missing_receipt_and_digest_conflict(tmp_path):
    approval_id, snapshot = _issued_snapshot()
    guard = DurableApprovalConsumptionGuard(tmp_path / "guard.sqlite3")
    registry = ApprovalRegistry.from_recovery_snapshot(
        snapshot, signing_key=KEY, authorize_approver=lambda *_: True,
        clock=lambda: 120.0, durable_consumption_guard=guard,
    )
    assert registry.reconcile_durable_consumption(approval_id)["status"] == "NO_DURABLE_RECEIPT"
    guard.consume(
        approval_id, request_digest="a" * 64, consumer_id="other", consumed_at=120.0,
    )
    assert registry.reconcile_durable_consumption(approval_id)["status"] == "REQUEST_DIGEST_CONFLICT"


def test_reconciliation_quarantines_invalid_audit_and_invalid_record_signature(tmp_path):
    from dataclasses import replace

    approval_id, snapshot = _issued_snapshot()
    guard = DurableApprovalConsumptionGuard(tmp_path / "guard.sqlite3")
    registry = ApprovalRegistry.from_recovery_snapshot(
        snapshot, signing_key=KEY, authorize_approver=lambda *_: True,
        clock=lambda: 120.0, durable_consumption_guard=guard,
    )
    registry.events[0]["event_digest"] = "0" * 64
    assert registry.reconcile_durable_consumption(approval_id)["status"] == "AUDIT_CHAIN_INVALID"

    fresh_id, fresh_snapshot = _issued_snapshot()
    fresh = ApprovalRegistry.from_recovery_snapshot(
        fresh_snapshot, signing_key=KEY, authorize_approver=lambda *_: True,
        clock=lambda: 120.0, durable_consumption_guard=guard,
    )
    fresh._records[fresh_id] = replace(fresh._records[fresh_id], signature="0" * 64)
    assert fresh.reconcile_durable_consumption(fresh_id)["status"] == "APPROVAL_SIGNATURE_INVALID"


def test_reconciliation_propagates_authoritative_reader_failure(tmp_path, monkeypatch):
    approval_id, snapshot = _issued_snapshot()
    guard = DurableApprovalConsumptionGuard(tmp_path / "guard.sqlite3")
    registry = ApprovalRegistry.from_recovery_snapshot(
        snapshot, signing_key=KEY, authorize_approver=lambda *_: True,
        clock=lambda: 120.0, durable_consumption_guard=guard,
    )

    def unreadable(_approval_id):
        raise OSError("durable store unavailable")

    monkeypatch.setattr(guard, "verified_lookup", unreadable)
    try:
        registry.reconcile_durable_consumption(approval_id)
    except OSError as exc:
        assert "unavailable" in str(exc)
    else:
        raise AssertionError("reader failure was incorrectly treated as absence")



def test_reconciliation_does_not_mask_unexpected_validator_failures(tmp_path, monkeypatch):
    approval_id, snapshot = _issued_snapshot()
    guard = DurableApprovalConsumptionGuard(tmp_path / "guard.sqlite3")
    registry = ApprovalRegistry.from_recovery_snapshot(
        snapshot, signing_key=KEY, authorize_approver=lambda *_: True,
        clock=lambda: 120.0, durable_consumption_guard=guard,
    )

    def unexpected_failure(*_args, **_kwargs):
        raise RuntimeError("unexpected validator defect")

    monkeypatch.setattr(
        ApprovalRegistry, "from_recovery_snapshot",
        classmethod(lambda cls, *_args, **_kwargs: unexpected_failure()),
    )
    try:
        registry.reconcile_durable_consumption(approval_id)
    except RuntimeError as exc:
        assert "unexpected validator defect" in str(exc)
    else:
        raise AssertionError("unexpected validator failure was hidden as invalid audit")


def test_reconciliation_rejects_malformed_durable_receipts(tmp_path, monkeypatch):
    approval_id, snapshot = _issued_snapshot()
    guard = DurableApprovalConsumptionGuard(tmp_path / "guard.sqlite3")
    registry = ApprovalRegistry.from_recovery_snapshot(
        snapshot, signing_key=KEY, authorize_approver=lambda *_: True,
        clock=lambda: 120.0, durable_consumption_guard=guard,
    )
    malformed_receipts = [
        {"approval_id": approval_id, "request_digest": REQUEST_DIGEST},
        {
            "approval_id": approval_id, "request_digest": REQUEST_DIGEST,
            "consumer_id": "", "consumed_at": 120.0,
        },
        {
            "approval_id": approval_id, "request_digest": REQUEST_DIGEST,
            "consumer_id": "tect", "consumed_at": True,
        },
        {
            "approval_id": approval_id, "request_digest": "not-a-digest",
            "consumer_id": "tect", "consumed_at": 120.0,
        },
    ]

    for receipt in malformed_receipts:
        monkeypatch.setattr(
            guard, "verified_lookup", lambda _approval_id, value=receipt: value,
        )
        result = registry.reconcile_durable_consumption(approval_id)
        assert result["status"] == "DURABLE_RECEIPT_INVALID"


def test_governed_recovery_appends_distinct_event_and_restores_consumed_projection(
    tmp_path, monkeypatch,
):
    approval_id, snapshot = _issued_snapshot()
    path = tmp_path / "durable.sqlite3"
    guard = DurableApprovalConsumptionGuard(path)
    registry = ApprovalRegistry.from_recovery_snapshot(
        snapshot, signing_key=KEY, authorize_approver=lambda *_: True,
        clock=lambda: 120.0, authorize_recovery=lambda *_: True, durable_consumption_guard=guard,
    )
    original_consume = guard.consume

    def commit_then_interrupt(*args, **kwargs):
        original_consume(*args, **kwargs)
        raise RuntimeError("post-commit interruption")

    monkeypatch.setattr(guard, "consume", commit_then_interrupt)
    try:
        registry.consume(
            approval_id, request_digest=REQUEST_DIGEST, consumer_id="tect",
        )
    except RuntimeError:
        pass
    else:
        raise AssertionError("fault injection did not interrupt consumption")

    recovered = registry.recover_durable_consumption(
        approval_id, recovered_by="recovery-reviewer", now=130.0,
    )
    assert recovered["recovered"] is True
    assert recovered["decision"] == "RECOVERY_RECORDED"
    assert registry.record_snapshot(approval_id)["status"] == "CONSUMED"
    recovery_event = registry.events[-1]
    assert recovery_event["event_type"] == "APPROVAL_CONSUMPTION_RECOVERY_RECORDED"
    assert recovery_event["payload"]["consumed_at"] == 120.0
    assert recovery_event["payload"]["recovered_at"] == 130.0
    assert recovery_event["payload"]["recovered_by"] == "recovery-reviewer"
    assert registry.audit_is_valid()

    restored = ApprovalRegistry.from_recovery_snapshot(
        registry.recovery_snapshot(), signing_key=KEY,
        authorize_approver=lambda *_: True, clock=lambda: 140.0,
        durable_consumption_guard=DurableApprovalConsumptionGuard(path),
    )
    assert restored.record_snapshot(approval_id)["status"] == "CONSUMED"
    assert restored.reconcile_durable_consumption(approval_id)["status"] == "ALREADY_CONSISTENT"


def test_governed_recovery_requires_authorized_actor_and_preserves_gap_on_denial(
    tmp_path, monkeypatch,
):
    approval_id, snapshot = _issued_snapshot()
    path = tmp_path / "durable.sqlite3"
    guard = DurableApprovalConsumptionGuard(path)
    registry = ApprovalRegistry.from_recovery_snapshot(
        snapshot, signing_key=KEY, authorize_approver=lambda *_: True,
        clock=lambda: 130.0, durable_consumption_guard=guard,
    )
    original_consume = guard.consume

    def commit_then_interrupt(*args, **kwargs):
        original_consume(*args, **kwargs)
        raise RuntimeError("post-commit interruption")

    monkeypatch.setattr(guard, "consume", commit_then_interrupt)
    try:
        registry.consume(approval_id, request_digest=REQUEST_DIGEST, consumer_id="tect")
    except RuntimeError:
        pass

    registry._authorize_recovery = lambda actor, _digest: actor == "authorized-recovery"
    before = registry.recovery_snapshot()
    try:
        registry.recover_durable_consumption(
            approval_id, recovered_by="unauthorized", now=130.0,
        )
    except PermissionError:
        pass
    else:
        raise AssertionError("unauthorized recovery was accepted")
    assert registry.recovery_snapshot() == before
    assert registry.record_snapshot(approval_id)["status"] == "ISSUED"


def test_governed_recovery_is_idempotent_and_does_not_invent_missing_receipt(tmp_path):
    approval_id, snapshot = _issued_snapshot()
    guard = DurableApprovalConsumptionGuard(tmp_path / "durable.sqlite3")
    registry = ApprovalRegistry.from_recovery_snapshot(
        snapshot, signing_key=KEY, authorize_approver=lambda *_: True,
        clock=lambda: 130.0, durable_consumption_guard=guard,
    )
    missing = registry.recover_durable_consumption(
        approval_id, recovered_by="recovery-reviewer", now=130.0,
    )
    assert missing == {
        "recovered": False, "decision": "NO_DURABLE_RECEIPT",
        "approval_id": approval_id,
    }

    assert registry.consume(
        approval_id, request_digest=REQUEST_DIGEST, consumer_id="tect", now=120.0,
    )["allowed"] is True
    # An ordinary matching consumption is already consistent and needs no recovery event.
    before_count = len(registry.events)
    again = registry.recover_durable_consumption(
        approval_id, recovered_by="recovery-reviewer", now=130.0,
    )
    assert again["decision"] == "ALREADY_CONSISTENT"
    assert len(registry.events) == before_count


def test_post_commit_crash_reconciles_live_projection_without_fabricating_audit(
    tmp_path, monkeypatch,
):
    approval_id, snapshot = _issued_snapshot()
    path = tmp_path / "durable-approval.sqlite3"
    guard = DurableApprovalConsumptionGuard(path)
    registry = ApprovalRegistry.from_recovery_snapshot(
        snapshot, signing_key=KEY, authorize_approver=lambda *_: True,
        clock=lambda: 120.0, durable_consumption_guard=guard,
    )
    original_consume = guard.consume

    def commit_then_crash(*args, **kwargs):
        original_consume(*args, **kwargs)
        raise RuntimeError("injected interruption after durable commit")

    monkeypatch.setattr(guard, "consume", commit_then_crash)
    try:
        registry.consume(approval_id, request_digest=REQUEST_DIGEST, consumer_id="tect")
    except RuntimeError:
        pass
    else:
        raise AssertionError("fault injection did not interrupt consumption")

    audit_before = [dict(event) for event in registry.events]
    first = registry.reconcile_durable_projection(approval_id)
    second = registry.reconcile_durable_projection(approval_id)

    assert first == second
    assert first["status"] == "QUARANTINED_DURABLE_CONSUMPTION_AUDIT_GAP"
    projection = registry.record_snapshot(approval_id)
    assert projection["status"] == "ISSUED"  # signed lifecycle projection is not rewritten
    assert projection["reconciliation"]["status"] == first["status"]
    assert registry.events == audit_before
    denied = registry.consume(
        approval_id, request_digest=REQUEST_DIGEST, consumer_id="tect",
    )
    assert denied["allowed"] is False
    assert denied["decision"] == "APPROVAL_ALREADY_CONSUMED"
    assert registry.events == audit_before

    # The process-local overlay is intentionally not serialized as signed history.
    recovered = registry.recovery_snapshot()
    assert "reconciliation" not in recovered["records"][0]
    restored = ApprovalRegistry.from_recovery_snapshot(
        recovered, signing_key=KEY, authorize_approver=lambda *_: True,
        clock=lambda: 121.0, durable_consumption_guard=DurableApprovalConsumptionGuard(path),
    )
    assert restored.consume(
        approval_id, request_digest=REQUEST_DIGEST, consumer_id="tect",
    )["decision"] == "APPROVAL_ALREADY_CONSUMED"


def test_durable_reconciliation_fails_closed_when_verified_lookup_fails(
    tmp_path, monkeypatch,
):
    approval_id, snapshot = _issued_snapshot()
    guard = DurableApprovalConsumptionGuard(tmp_path / "durable-approval.sqlite3")
    registry = ApprovalRegistry.from_recovery_snapshot(
        snapshot, signing_key=KEY, authorize_approver=lambda *_: True,
        clock=lambda: 120.0, durable_consumption_guard=guard,
    )

    def fail_lookup(_approval_id):
        raise OSError("injected durable read failure")

    monkeypatch.setattr(guard, "verified_lookup", fail_lookup)
    with pytest.raises(OSError, match="durable read failure"):
        registry.reconcile_durable_projection(approval_id)
    with pytest.raises(OSError, match="durable read failure"):
        registry.consume(
            approval_id, request_digest=REQUEST_DIGEST, consumer_id="tect",
        )
    assert registry.record_snapshot(approval_id)["status"] == "ISSUED"



def test_reconciliation_quarantines_receipt_digest_conflict(tmp_path, monkeypatch):
    approval_id, snapshot = _issued_snapshot()
    guard = DurableApprovalConsumptionGuard(tmp_path / "durable-approval.sqlite3")
    registry = ApprovalRegistry.from_recovery_snapshot(
        snapshot, signing_key=KEY, authorize_approver=lambda *_: True,
        clock=lambda: 120.0, durable_consumption_guard=guard,
    )
    guard.consume(
        approval_id, request_digest="f" * 64, consumer_id="unexpected", consumed_at=120.0,
    )
    result = registry.reconcile_durable_projection(approval_id)
    assert result["status"] == "QUARANTINED_DURABLE_RECEIPT_CONFLICT"
    assert result["receipt_present"] is True
    denied = registry.consume(
        approval_id, request_digest=REQUEST_DIGEST, consumer_id="tect",
    )
    assert denied["allowed"] is False
    assert denied["decision"] == "APPROVAL_DURABLE_RECEIPT_CONFLICT"


def test_reconciliation_quarantines_malformed_receipt(tmp_path, monkeypatch):
    approval_id, snapshot = _issued_snapshot()
    guard = DurableApprovalConsumptionGuard(tmp_path / "durable-approval.sqlite3")
    registry = ApprovalRegistry.from_recovery_snapshot(
        snapshot, signing_key=KEY, authorize_approver=lambda *_: True,
        clock=lambda: 120.0, durable_consumption_guard=guard,
    )
    monkeypatch.setattr(
        guard, "verified_lookup",
        lambda _approval_id: {
            "approval_id": approval_id, "request_digest": REQUEST_DIGEST,
            "consumer_id": "", "consumed_at": float("nan"),
        },
    )
    result = registry.reconcile_durable_projection(approval_id)
    assert result["status"] == "QUARANTINED_MALFORMED_DURABLE_RECEIPT"
    denied = registry.consume(
        approval_id, request_digest=REQUEST_DIGEST, consumer_id="tect",
    )
    assert denied["allowed"] is False
    assert denied["decision"] == "APPROVAL_DURABLE_RECEIPT_CONFLICT"


def test_verified_absence_preserves_issued_projection(tmp_path):
    approval_id, snapshot = _issued_snapshot()
    guard = DurableApprovalConsumptionGuard(tmp_path / "durable-approval.sqlite3")
    registry = ApprovalRegistry.from_recovery_snapshot(
        snapshot, signing_key=KEY, authorize_approver=lambda *_: True,
        clock=lambda: 120.0, durable_consumption_guard=guard,
    )
    result = registry.reconcile_durable_projection(approval_id)
    assert result["status"] == "NO_DURABLE_CONSUMPTION_OBSERVED"
    assert registry.record_snapshot(approval_id)["status"] == "ISSUED"



def test_instance_restore_preserves_guard_and_reconciles_committed_receipt(tmp_path):
    approval_id, snapshot = _issued_snapshot()
    path = tmp_path / "durable-approval.sqlite3"
    guard = DurableApprovalConsumptionGuard(path)
    registry = ApprovalRegistry.from_recovery_snapshot(
        snapshot, signing_key=KEY, authorize_approver=lambda *_: True,
        clock=lambda: 120.0, durable_consumption_guard=guard,
    )
    guard.consume(
        approval_id, request_digest=REQUEST_DIGEST, consumer_id="tect", consumed_at=120.0,
    )

    restored = registry.restore_verified_snapshot(registry.recovery_snapshot())
    disposition = restored.reconcile_durable_projection(approval_id)
    assert disposition["status"] == "QUARANTINED_DURABLE_CONSUMPTION_AUDIT_GAP"
    denied = restored.consume(
        approval_id, request_digest=REQUEST_DIGEST, consumer_id="tect",
    )
    assert denied["allowed"] is False
    assert denied["decision"] == "APPROVAL_ALREADY_CONSUMED"



def test_quarantine_is_sticky_if_previously_observed_receipt_disappears(tmp_path):
    approval_id, snapshot = _issued_snapshot()
    path = tmp_path / "durable-approval.sqlite3"
    guard = DurableApprovalConsumptionGuard(path)
    registry = ApprovalRegistry.from_recovery_snapshot(
        snapshot, signing_key=KEY, authorize_approver=lambda *_: True,
        clock=lambda: 120.0, durable_consumption_guard=guard,
    )
    guard.consume(
        approval_id, request_digest=REQUEST_DIGEST, consumer_id="tect", consumed_at=120.0,
    )
    first = registry.reconcile_durable_projection(approval_id)
    assert first["status"] == "QUARANTINED_DURABLE_CONSUMPTION_AUDIT_GAP"

    with sqlite3.connect(path) as connection:
        connection.execute("DELETE FROM consumed_approvals WHERE approval_id = ?", (approval_id,))

    second = registry.reconcile_durable_projection(approval_id)
    assert second["status"] == "QUARANTINED_DURABLE_RECEIPT_DISAPPEARED"
    assert second["receipt_present"] is False
    denied = registry.consume(
        approval_id, request_digest=REQUEST_DIGEST, consumer_id="tect",
    )
    assert denied["allowed"] is False
    assert denied["decision"] == "APPROVAL_RECONCILIATION_QUARANTINED"


def test_signed_consumption_without_durable_receipt_is_quarantined(tmp_path):
    approval_id, snapshot = _issued_snapshot()
    registry = ApprovalRegistry.from_recovery_snapshot(
        snapshot, signing_key=KEY, authorize_approver=lambda *_: True,
        clock=lambda: 120.0,
    )
    consumed = registry.consume(
        approval_id, request_digest=REQUEST_DIGEST, consumer_id="tect",
    )
    assert consumed["allowed"] is True
    registry._durable_consumption_guard = DurableApprovalConsumptionGuard(
        tmp_path / "durable-approval.sqlite3"
    )

    result = registry.reconcile_durable_projection(approval_id)
    assert result["status"] == "QUARANTINED_DURABLE_RECEIPT_MISSING_FOR_SIGNED_CONSUMPTION"
    denied = registry.consume(
        approval_id, request_digest=REQUEST_DIGEST, consumer_id="tect",
    )
    assert denied["allowed"] is False



@pytest.mark.parametrize(
    ("receipt_consumer", "receipt_time"),
    [("different-consumer", 120.0), ("tect", 121.0)],
)
def test_reconciliation_quarantines_receipt_audit_identity_mismatch(
    tmp_path, receipt_consumer, receipt_time,
):
    approval_id, snapshot = _issued_snapshot()
    guard = DurableApprovalConsumptionGuard(tmp_path / "durable-approval.sqlite3")
    registry = ApprovalRegistry.from_recovery_snapshot(
        snapshot, signing_key=KEY, authorize_approver=lambda *_: True,
        clock=lambda: 120.0, durable_consumption_guard=guard,
    )
    assert registry.consume(
        approval_id, request_digest=REQUEST_DIGEST, consumer_id="tect", now=120.0,
    )["allowed"] is True
    with sqlite3.connect(guard.database) as connection:
        connection.execute(
            """UPDATE consumed_approvals
               SET consumer_id = ?, consumed_at = ?
               WHERE approval_id = ?""",
            (receipt_consumer, receipt_time, approval_id),
        )
    result = registry.reconcile_durable_projection(approval_id)
    assert result["status"] == "QUARANTINED_DURABLE_RECEIPT_AUDIT_CONFLICT"
    denied = registry.consume(
        approval_id, request_digest=REQUEST_DIGEST, consumer_id="tect",
    )
    assert denied["allowed"] is False


def _consume_in_independent_process(database, snapshot, approval_id, start_event, output):
    """Worker entry point: each process owns its registry and SQLite guard."""
    import multiprocessing

    try:
        guard = DurableApprovalConsumptionGuard(database, timeout=10.0)
        registry = ApprovalRegistry.from_recovery_snapshot(
            snapshot,
            signing_key=KEY,
            authorize_approver=lambda *_: True,
            clock=lambda: 120.0,
            durable_consumption_guard=guard,
        )
        output.put(("ready", multiprocessing.current_process().pid))
        if not start_event.wait(timeout=10.0):
            raise TimeoutError("parent did not release process start barrier")
        result = registry.consume(
            approval_id, request_digest=REQUEST_DIGEST, consumer_id="tect",
        )
        output.put(("result", result["allowed"], result["decision"]))
    except Exception as exc:  # noqa: BLE001 -- report child failures to the parent process.
        output.put(("error", type(exc).__name__, str(exc)))


def test_separate_processes_cannot_consume_the_same_approval(tmp_path):
    import multiprocessing

    approval_id, snapshot = _issued_snapshot()
    database = str(tmp_path / "multi-process-approval.sqlite3")
    context = multiprocessing.get_context("spawn")
    start_event = context.Event()
    output = context.Queue()
    processes = [
        context.Process(
            target=_consume_in_independent_process,
            args=(database, snapshot, approval_id, start_event, output),
        )
        for _ in range(2)
    ]

    for process in processes:
        process.start()

    messages = [output.get(timeout=20.0) for _ in processes]
    assert all(message[0] == "ready" for message in messages), messages
    start_event.set()
    results = [output.get(timeout=20.0) for _ in processes]

    for process in processes:
        process.join(timeout=20.0)
        if process.is_alive():
            process.terminate()
            process.join(timeout=5.0)
            pytest.fail("approval consumer process did not terminate")
        assert process.exitcode == 0

    errors = [message for message in results if message[0] == "error"]
    assert not errors, errors
    decisions = [message for message in results if message[0] == "result"]
    assert len(decisions) == 2
    assert sum(message[1] is True for message in decisions) == 1
    assert sum(message[2] == "APPROVAL_ALREADY_CONSUMED" for message in decisions) == 1

    receipt = DurableApprovalConsumptionGuard(database).verified_lookup(approval_id)
    assert receipt is not None
    assert receipt["request_digest"] == REQUEST_DIGEST
    assert receipt["consumer_id"] == "tect"


def _consume_then_terminate_after_durable_commit(database, snapshot, approval_id):
    """Exit the OS process after SQLite commits but before registry projection updates."""
    import os

    guard = DurableApprovalConsumptionGuard(database, timeout=10.0)
    registry = ApprovalRegistry.from_recovery_snapshot(
        snapshot,
        signing_key=KEY,
        authorize_approver=lambda *_: True,
        clock=lambda: 120.0,
        durable_consumption_guard=guard,
    )
    original_consume = guard.consume

    def commit_then_terminate(*args, **kwargs):
        original_consume(*args, **kwargs)
        os._exit(73)

    guard.consume = commit_then_terminate
    registry.consume(
        approval_id, request_digest=REQUEST_DIGEST, consumer_id="tect",
    )
    os._exit(74)  # pragma: no cover -- reaching this line means injection failed.


def test_os_process_termination_after_durable_commit_is_fail_closed(tmp_path):
    import multiprocessing

    approval_id, snapshot = _issued_snapshot()
    database = str(tmp_path / "process-crash-approval.sqlite3")
    context = multiprocessing.get_context("spawn")
    process = context.Process(
        target=_consume_then_terminate_after_durable_commit,
        args=(database, snapshot, approval_id),
    )
    process.start()
    process.join(timeout=20.0)
    if process.is_alive():
        process.terminate()
        process.join(timeout=5.0)
        pytest.fail("crash-injection worker did not terminate")
    assert process.exitcode == 73

    # The parent observes the committed receipt despite the child never updating
    # its in-memory lifecycle projection or returning a result to its caller.
    recovered_guard = DurableApprovalConsumptionGuard(database, timeout=10.0)
    receipt = recovered_guard.verified_lookup(approval_id)
    assert receipt is not None
    assert receipt["request_digest"] == REQUEST_DIGEST
    assert receipt["consumer_id"] == "tect"
    assert receipt["consumed_at"] == 120.0

    restarted = ApprovalRegistry.from_recovery_snapshot(
        snapshot,
        signing_key=KEY,
        authorize_approver=lambda *_: True,
        clock=lambda: 121.0,
        durable_consumption_guard=recovered_guard,
    )
    denied = restarted.consume(
        approval_id, request_digest=REQUEST_DIGEST, consumer_id="tect",
    )
    assert denied["allowed"] is False
    assert denied["decision"] == "APPROVAL_ALREADY_CONSUMED"
