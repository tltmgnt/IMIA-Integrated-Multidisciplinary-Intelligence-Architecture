from concurrent.futures import ThreadPoolExecutor  # noqa: I001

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
