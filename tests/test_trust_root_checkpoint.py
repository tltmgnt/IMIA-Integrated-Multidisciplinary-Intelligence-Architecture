import hashlib

import pytest

from imia.trust_root_checkpoint import (
    TrustRootCheckpointAnchorConflict,
    TrustRootCheckpointError,
    TrustRootCheckpointRollbackError,
    TrustRootCheckpointSignatureError,
    sign_trust_root_snapshot,
    verify_and_anchor_trust_root_snapshot,
)


class TestAnchor:
    """Process-local test double only; never a production anti-rollback anchor."""

    def __init__(self):
        self.records = {}
        self.conflict = False

    def load(self, store_id):
        return self.records.get(store_id)

    def compare_and_set(self, store_id, expected, replacement):
        if self.conflict:
            return False
        if self.records.get(store_id) != expected:
            return False
        self.records[store_id] = replacement
        return True


def snapshot(count=1, head=None):
    return {
        "schema": "imia.durable-trust-root-snapshot.v1",
        "store_id": "production",
        "event_count": count,
        "head_digest": head or hashlib.sha256(f"head-{count}".encode()).hexdigest(),
        "registry": {"records": []},
        "external_signature": None,
        "external_anchor_required": True,
    }


def fake_signer(payload):
    return hashlib.sha256(b"test-only-key:" + payload).digest()


def fake_verifier(signer_id, payload, signature):
    return signer_id == "test-publisher" and signature == fake_signer(payload)


def signed(value):
    return sign_trust_root_snapshot(value, "test-publisher", fake_signer)


def test_first_valid_checkpoint_enrolls_external_anchor():
    value = snapshot()
    anchor = TestAnchor()
    result = verify_and_anchor_trust_root_snapshot(
        value, signed(value), fake_verifier, anchor,
    )
    assert result["accepted"]
    assert result["anchor_advanced"]
    assert anchor.load("production")["head_digest"] == value["head_digest"]


def test_identical_checkpoint_is_idempotently_accepted():
    value = snapshot()
    anchor = TestAnchor()
    checkpoint = signed(value)
    verify_and_anchor_trust_root_snapshot(value, checkpoint, fake_verifier, anchor)
    result = verify_and_anchor_trust_root_snapshot(
        value, checkpoint, fake_verifier, anchor,
    )
    assert result["accepted"]
    assert not result["anchor_advanced"]


def test_older_signed_checkpoint_is_rejected_as_rollback():
    anchor = TestAnchor()
    newer = snapshot(2)
    older = snapshot(1)
    verify_and_anchor_trust_root_snapshot(newer, signed(newer), fake_verifier, anchor)
    with pytest.raises(TrustRootCheckpointRollbackError, match="older"):
        verify_and_anchor_trust_root_snapshot(
            older, signed(older), fake_verifier, anchor,
        )


def test_same_sequence_with_different_head_is_rejected():
    anchor = TestAnchor()
    first = snapshot(2, "a" * 64)
    conflicting = snapshot(2, "b" * 64)
    verify_and_anchor_trust_root_snapshot(first, signed(first), fake_verifier, anchor)
    with pytest.raises(TrustRootCheckpointRollbackError, match="same sequence"):
        verify_and_anchor_trust_root_snapshot(
            conflicting, signed(conflicting), fake_verifier, anchor,
        )


def test_snapshot_mutation_after_signing_is_rejected():
    value = snapshot()
    checkpoint = signed(value)
    value["registry"]["records"].append({"trust_root_id": "attacker"})
    with pytest.raises(TrustRootCheckpointSignatureError, match="payload digest"):
        verify_and_anchor_trust_root_snapshot(
            value, checkpoint, fake_verifier, TestAnchor(),
        )


def test_untrusted_publisher_signature_is_rejected():
    value = snapshot()
    with pytest.raises(TrustRootCheckpointSignatureError, match="invalid"):
        verify_and_anchor_trust_root_snapshot(
            value, signed(value),
            lambda signer_id, payload, signature: False,
            TestAnchor(),
        )


def test_external_anchor_compare_and_set_conflict_fails_closed():
    value = snapshot()
    anchor = TestAnchor()
    anchor.conflict = True
    with pytest.raises(TrustRootCheckpointAnchorConflict, match="concurrently"):
        verify_and_anchor_trust_root_snapshot(
            value, signed(value), fake_verifier, anchor,
        )


def test_checkpoint_rejects_malformed_sequence_and_digest():
    anchor = TestAnchor()
    bad_count = snapshot()
    bad_count["event_count"] = True
    with pytest.raises(TrustRootCheckpointError, match="event_count"):
        verify_and_anchor_trust_root_snapshot(
            bad_count, signed(bad_count), fake_verifier, anchor,
        )
    bad_digest = snapshot()
    bad_digest["head_digest"] = "not-a-digest"
    with pytest.raises(TrustRootCheckpointError, match="head_digest"):
        verify_and_anchor_trust_root_snapshot(
            bad_digest, signed(bad_digest), fake_verifier, anchor,
        )
