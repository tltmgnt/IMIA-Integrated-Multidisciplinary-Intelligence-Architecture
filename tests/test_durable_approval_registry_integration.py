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
