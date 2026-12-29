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
