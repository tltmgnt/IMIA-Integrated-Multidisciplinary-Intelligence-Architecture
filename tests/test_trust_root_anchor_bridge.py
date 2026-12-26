"""Tests for the W9.1e trust-root to remote-anchor bridge."""
import hashlib

import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from imia.trust_root_anchor_bridge import (
    TrustRootAnchorBridgeError,
    prepare_trust_root_anchor_update,
    verify_trust_root_anchor_receipt,
)


def _snapshot(event_count=3, head=None):
    return {
        "schema": "imia.durable-trust-root-snapshot.v1",
        "store_id": "registry-alpha",
        "event_count": event_count,
        "head_digest": head or hashlib.sha256(b"event-head").hexdigest(),
    }


def test_prepare_binds_complete_snapshot_and_uses_independent_anchor_sequence():
    key = Ed25519PrivateKey.generate()
    prepared = prepare_trust_root_anchor_update(
        snapshot=_snapshot(event_count=27),
        request_id="checkpoint-001",
        expected_anchor_sequence=4,
        expected_snapshot_sha256=hashlib.sha256(b"prior-snapshot").hexdigest(),
        authorization_private_key=key,
    )
    assert prepared["next_anchor_sequence"] == 5
    assert prepared["snapshot_event_count"] == 27
    assert prepared["request"]["next_sequence"] == 5
    assert prepared["request"]["next_snapshot_sha256"] == prepared["snapshot_sha256"]
    assert prepared["request"]["root_fingerprint"] == prepared["anchor_domain_fingerprint"]


def test_snapshot_mutation_changes_anchored_digest():
    key = Ed25519PrivateKey.generate()
    common = {
        "request_id": "checkpoint-001",
        "expected_anchor_sequence": 0,
        "expected_snapshot_sha256": None,
        "authorization_private_key": key,
    }
    first = prepare_trust_root_anchor_update(snapshot=_snapshot(1), **common)
    second = prepare_trust_root_anchor_update(snapshot=_snapshot(2), **{
        **common, "request_id": "checkpoint-002",
    })
    assert first["snapshot_sha256"] != second["snapshot_sha256"]


@pytest.mark.parametrize("bad", [
    {"schema": "wrong", "store_id": "x", "event_count": 0, "head_digest": "0" * 64},
    {"schema": "imia.durable-trust-root-snapshot.v1", "store_id": "x",
     "event_count": True, "head_digest": "0" * 64},
    {"schema": "imia.durable-trust-root-snapshot.v1", "store_id": "x",
     "event_count": 0, "head_digest": "not-a-digest"},
])
def test_malformed_snapshot_fails_closed(bad):
    with pytest.raises(TrustRootAnchorBridgeError):
        prepare_trust_root_anchor_update(
            snapshot=bad, request_id="checkpoint", expected_anchor_sequence=0,
            expected_snapshot_sha256=None,
            authorization_private_key=Ed25519PrivateKey.generate(),
        )


def test_receipt_verification_binds_request_and_snapshot():
    auth_key = Ed25519PrivateKey.generate()
    service_key = Ed25519PrivateKey.generate()
    prepared = prepare_trust_root_anchor_update(
        snapshot=_snapshot(),
        request_id="checkpoint-001",
        expected_anchor_sequence=0,
        expected_snapshot_sha256=None,
        authorization_private_key=auth_key,
    )
    # A correctly signed receipt is built by the W27.5 anchor in integration
    # tests. A structurally valid but unrelated receipt must not be accepted.
    unrelated = {
        "schema": "imia.w27-5-anchor-receipt.v1",
        "request_id": "other-request",
        "request_payload_sha256": "0" * 64,
        "root_fingerprint": prepared["anchor_domain_fingerprint"],
        "expected_sequence": 0,
        "expected_snapshot_sha256": None,
        "next_sequence": 1,
        "next_snapshot_sha256": prepared["snapshot_sha256"],
        "service_key_fingerprint": hashlib.sha256(
            service_key.public_key().public_bytes(
                serialization.Encoding.Raw, serialization.PublicFormat.Raw,
            )
        ).hexdigest(),
        "receipt_sha256": "0" * 64,
        "receipt_signature": "AA==",
    }
    result = verify_trust_root_anchor_receipt(
        receipt=unrelated, receipt_public_key=service_key.public_key(),
        prepared_update=prepared,
    )
    assert result["valid"] is False
    assert result["errors"]
