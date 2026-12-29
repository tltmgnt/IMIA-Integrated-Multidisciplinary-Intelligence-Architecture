import copy
import hashlib
import hmac

import pytest

from imia.approval_registry import ApprovalRegistry, _canonical, approval_request_digest


KEY = b"test-signing-key-that-is-at-least-32-bytes-long"


def _registry():
    return ApprovalRegistry(
        signing_key=KEY,
        authorize_approver=lambda approver, digest: True,
        clock=lambda: 100.0,
    )


def _issued(registry, *, expires_at=200.0):
    return registry.issue(
        request_digest=approval_request_digest({"action": "run", "scope": "test"}),
        approver_id="reviewer-1",
        reason="approved test action",
        issued_at=100.0,
        expires_at=expires_at,
    )


@pytest.mark.parametrize("terminal", ["issued", "consumed", "revoked", "expired"])
def test_recovery_round_trip_preserves_approval_lifecycle(terminal):
    original = _registry()
    issued = _issued(original, expires_at=150.0 if terminal == "expired" else 200.0)
    if terminal == "consumed":
        original.consume(issued["approval_id"], request_digest=issued["request_digest"], now=120.0)
    elif terminal == "revoked":
        original.revoke(issued["approval_id"], revoked_by="reviewer-2", reason="withdrawn", now=120.0)
    elif terminal == "expired":
        original.consume(issued["approval_id"], request_digest=issued["request_digest"], now=150.0)

    snapshot = original.recovery_snapshot()
    restored = ApprovalRegistry.from_recovery_snapshot(
        snapshot, signing_key=KEY,
        authorize_approver=lambda approver, digest: True,
        clock=lambda: 125.0,
    )
    assert restored.snapshot()["records"] == original.snapshot()["records"]
    assert restored.events == original.events
    assert restored.audit_is_valid() is True
    if terminal in {"consumed", "revoked", "expired"}:
        denied = restored.consume(
            issued["approval_id"], request_digest=issued["request_digest"], now=125.0,
        )
        assert denied["allowed"] is False


def test_recovery_snapshot_does_not_export_signing_key():
    snapshot = _registry().recovery_snapshot()
    assert "signing_key" not in snapshot
    assert KEY.decode() not in str(snapshot)


def test_recovery_rejects_wrong_signing_key():
    registry = _registry()
    _issued(registry)
    with pytest.raises(ValueError, match="HMAC"):
        ApprovalRegistry.from_recovery_snapshot(
            registry.recovery_snapshot(),
            signing_key=b"wrong-key-that-is-also-long-enough-for-validation",
            authorize_approver=lambda *_: True,
        )


def test_recovery_rejects_tampered_event_chain():
    registry = _registry()
    _issued(registry)
    snapshot = copy.deepcopy(registry.recovery_snapshot())
    snapshot["events"][0]["payload"]["approver_id"] = "attacker"
    with pytest.raises(ValueError, match="snapshot HMAC"):
        ApprovalRegistry.from_recovery_snapshot(
            snapshot, signing_key=KEY, authorize_approver=lambda *_: True,
        )


def test_recovery_rejects_snapshot_status_that_disagrees_with_events():
    registry = _registry()
    _issued(registry)
    snapshot = copy.deepcopy(registry.recovery_snapshot())
    snapshot["records"][0]["status"] = "CONSUMED"
    snapshot["records"][0]["consumed_at"] = 120.0
    payload = {key: snapshot[key] for key in ("schema", "records", "events")}
    snapshot["snapshot_hmac"] = hmac.new(
        KEY, _canonical(payload), hashlib.sha256,
    ).hexdigest()
    with pytest.raises(ValueError, match="status disagrees"):
        ApprovalRegistry.from_recovery_snapshot(
            snapshot, signing_key=KEY, authorize_approver=lambda *_: True,
        )


def test_recovery_rejects_record_signature_tampering():
    registry = _registry()
    _issued(registry)
    snapshot = copy.deepcopy(registry.recovery_snapshot())
    snapshot["records"][0]["reason"] = "altered"
    with pytest.raises(ValueError, match="HMAC"):
        ApprovalRegistry.from_recovery_snapshot(
            snapshot, signing_key=KEY, authorize_approver=lambda *_: True,
        )


def test_recovery_rejects_deleted_terminal_event_even_if_chain_is_rewritten():
    registry = _registry()
    issued = _issued(registry)
    registry.consume(issued["approval_id"], request_digest=issued["request_digest"], now=120.0)
    snapshot = copy.deepcopy(registry.recovery_snapshot())
    snapshot["events"] = snapshot["events"][:1]
    with pytest.raises(ValueError, match="snapshot HMAC"):
        ApprovalRegistry.from_recovery_snapshot(
            snapshot, signing_key=KEY, authorize_approver=lambda *_: True,
        )


def test_instance_restores_historical_snapshot_with_its_host_trust_root():
    registry = _registry()
    issued = _issued(registry)
    historical = registry.recovery_snapshot()
    registry.consume(
        issued["approval_id"],
        request_digest=issued["request_digest"],
        now=120.0,
    )

    restored = registry.restore_verified_snapshot(historical)
    assert restored.record_snapshot(issued["approval_id"])["status"] == "ISSUED"
    assert restored.audit_is_valid() is True
