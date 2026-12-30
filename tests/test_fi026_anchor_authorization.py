from __future__ import annotations

import hashlib

import pytest

from imia.approval_policy_anchor import ApprovalPolicyAnchorError
from imia.approval_policy_anchor_auth import (
    AnchorAuthorizationRegistry,
    PrincipalCredential,
)
from imia.approval_policy_file_anchor import SQLiteHostMonotonicAnchor

ROOT = "a" * 64
OTHER_ROOT = "b" * 64
TOKEN = "test-only-token-with-at-least-32-bytes"
DIGEST = "1" * 64


def registry(scopes=frozenset({"read", "advance"})):
    return AnchorAuthorizationRegistry({
        "worker-1": PrincipalCredential(
            token_sha256=hashlib.sha256(TOKEN.encode()).hexdigest(),
            scopes=scopes,
            root_fingerprints=frozenset({ROOT}),
        )
    })


def test_authenticated_capability_reads_and_advances_anchor(tmp_path):
    raw = SQLiteHostMonotonicAnchor(tmp_path / "anchor.sqlite3")
    capability = registry().authorize(
        principal="worker-1", bearer_token=TOKEN,
        root_fingerprint=ROOT, anchor=raw,
    )
    assert capability.read_head(root_fingerprint=ROOT) == {
        "sequence": 0, "snapshot_sha256": None
    }
    assert capability.compare_and_swap(
        root_fingerprint=ROOT, expected_sequence=0,
        expected_snapshot_sha256=None, new_sequence=1,
        new_snapshot_sha256=DIGEST,
    )
    assert capability.read_head(root_fingerprint=ROOT)["sequence"] == 1


def test_invalid_bearer_token_fails_authentication(tmp_path):
    raw = SQLiteHostMonotonicAnchor(tmp_path / "anchor.sqlite3")
    with pytest.raises(ApprovalPolicyAnchorError, match="authentication failed"):
        registry().authorize(
            principal="worker-1", bearer_token="wrong-token-with-at-least-32-bytes",
            root_fingerprint=ROOT, anchor=raw,
        )


def test_unknown_principal_fails_authentication(tmp_path):
    raw = SQLiteHostMonotonicAnchor(tmp_path / "anchor.sqlite3")
    with pytest.raises(ApprovalPolicyAnchorError, match="authentication failed"):
        registry().authorize(
            principal="unknown", bearer_token=TOKEN,
            root_fingerprint=ROOT, anchor=raw,
        )


def test_read_only_principal_cannot_advance(tmp_path):
    raw = SQLiteHostMonotonicAnchor(tmp_path / "anchor.sqlite3")
    capability = registry(frozenset({"read"})).authorize(
        principal="worker-1", bearer_token=TOKEN,
        root_fingerprint=ROOT, anchor=raw,
    )
    assert capability.read_head(root_fingerprint=ROOT)["sequence"] == 0
    with pytest.raises(ApprovalPolicyAnchorError, match="not authorized"):
        capability.compare_and_swap(
            root_fingerprint=ROOT, expected_sequence=0,
            expected_snapshot_sha256=None, new_sequence=1,
            new_snapshot_sha256=DIGEST,
        )
    assert raw.read_head(root_fingerprint=ROOT)["sequence"] == 0


def test_advance_only_principal_can_advance_without_read_scope(tmp_path):
    raw = SQLiteHostMonotonicAnchor(tmp_path / "anchor.sqlite3")
    capability = registry(frozenset({"advance"})).authorize(
        principal="worker-1", bearer_token=TOKEN,
        root_fingerprint=ROOT, anchor=raw,
    )
    assert capability.compare_and_swap(
        root_fingerprint=ROOT,
        expected_sequence=0,
        expected_snapshot_sha256=None,
        new_sequence=1,
        new_snapshot_sha256=DIGEST,
    )
    with pytest.raises(ApprovalPolicyAnchorError, match="not authorized"):
        capability.read_head(root_fingerprint=ROOT)


def test_capability_does_not_retain_plaintext_bearer_token(tmp_path):
    raw = SQLiteHostMonotonicAnchor(tmp_path / "anchor.sqlite3")
    capability = registry().authorize(
        principal="worker-1", bearer_token=TOKEN,
        root_fingerprint=ROOT, anchor=raw,
    )
    assert not hasattr(capability, "_bearer_token")
    assert capability._token_sha256 == hashlib.sha256(TOKEN.encode()).hexdigest()


def test_capability_cannot_cross_root_boundary(tmp_path):
    raw = SQLiteHostMonotonicAnchor(tmp_path / "anchor.sqlite3")
    capability = registry().authorize(
        principal="worker-1", bearer_token=TOKEN,
        root_fingerprint=ROOT, anchor=raw,
    )
    with pytest.raises(ApprovalPolicyAnchorError, match="different root"):
        capability.read_head(root_fingerprint=OTHER_ROOT)


def test_revocation_invalidates_already_issued_capability(tmp_path):
    raw = SQLiteHostMonotonicAnchor(tmp_path / "anchor.sqlite3")
    auth = registry()
    capability = auth.authorize(
        principal="worker-1", bearer_token=TOKEN,
        root_fingerprint=ROOT, anchor=raw,
    )
    auth.revoke("worker-1")
    with pytest.raises(ApprovalPolicyAnchorError, match="authentication failed"):
        capability.read_head(root_fingerprint=ROOT)


def test_token_minimum_length_and_scope_validation():
    with pytest.raises(ApprovalPolicyAnchorError, match="32 UTF-8 bytes"):
        AnchorAuthorizationRegistry.token_digest("short")
    with pytest.raises(ValueError, match="scopes"):
        AnchorAuthorizationRegistry({
            "bad": PrincipalCredential(
                token_sha256=hashlib.sha256(TOKEN.encode()).hexdigest(),
                scopes=frozenset({"admin"}),
                root_fingerprints=frozenset({ROOT}),
            )
        })


def test_root_not_in_principal_grants_is_denied(tmp_path):
    raw = SQLiteHostMonotonicAnchor(tmp_path / "anchor.sqlite3")
    with pytest.raises(ApprovalPolicyAnchorError, match="not authorized for this root"):
        registry().authorize(
            principal="worker-1", bearer_token=TOKEN,
            root_fingerprint=OTHER_ROOT, anchor=raw,
        )
