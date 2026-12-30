from __future__ import annotations

import hashlib

import pytest

from imia.approval_policy_anchor import ApprovalPolicyAnchorError
from imia.approval_policy_anchor_auth import (
    AnchorAuthorizationRegistry,
    PrincipalCredential,
)

ROOT = "a" * 64
OTHER_ROOT = "b" * 64
TOKEN = "fi027-adversarial-test-token-with-32-bytes"
ROTATED = "fi027-rotated-test-token-with-32-bytes"
DIGEST = "c" * 64


class SpyAnchor:
    def __init__(self, *, fail_read: bool = False, fail_cas: bool = False):
        self.read_calls = 0
        self.cas_calls = 0
        self.fail_read = fail_read
        self.fail_cas = fail_cas
        self.head = {"sequence": 0, "snapshot_sha256": None}

    def read_head(self, *, root_fingerprint: str):
        self.read_calls += 1
        if self.fail_read:
            raise RuntimeError("injected read outage")
        return dict(self.head)

    def compare_and_swap(
        self, *, root_fingerprint: str, expected_sequence: int,
        expected_snapshot_sha256: str | None, new_sequence: int,
        new_snapshot_sha256: str,
    ) -> bool:
        self.cas_calls += 1
        if self.fail_cas:
            raise RuntimeError("injected CAS outage")
        if (self.head["sequence"], self.head["snapshot_sha256"]) != (
            expected_sequence, expected_snapshot_sha256
        ):
            return False
        self.head = {
            "sequence": new_sequence,
            "snapshot_sha256": new_snapshot_sha256,
        }
        return True


def make_registry(*, scopes=frozenset({"read", "advance"}), token=TOKEN):
    return AnchorAuthorizationRegistry({
        "worker": PrincipalCredential(
            token_sha256=hashlib.sha256(token.encode()).hexdigest(),
            scopes=scopes,
            root_fingerprints=frozenset({ROOT}),
        )
    })


def issue(registry, anchor, *, token=TOKEN):
    return registry.authorize(
        principal="worker", bearer_token=token,
        root_fingerprint=ROOT, anchor=anchor,
    )


def test_credential_rotation_invalidates_existing_capability():
    anchor = SpyAnchor()
    auth = make_registry()
    old = issue(auth, anchor)
    auth._credentials["worker"] = PrincipalCredential(
        token_sha256=hashlib.sha256(ROTATED.encode()).hexdigest(),
        scopes=frozenset({"read", "advance"}),
        root_fingerprints=frozenset({ROOT}),
    )
    with pytest.raises(ApprovalPolicyAnchorError, match="authentication failed"):
        old.read_head(root_fingerprint=ROOT)
    new = issue(auth, anchor, token=ROTATED)
    assert new.read_head(root_fingerprint=ROOT)["sequence"] == 0


def test_live_scope_downgrade_blocks_existing_advance_capability():
    anchor = SpyAnchor()
    auth = make_registry()
    capability = issue(auth, anchor)
    auth._credentials["worker"] = PrincipalCredential(
        token_sha256=hashlib.sha256(TOKEN.encode()).hexdigest(),
        scopes=frozenset({"read"}),
        root_fingerprints=frozenset({ROOT}),
    )
    with pytest.raises(ApprovalPolicyAnchorError, match="not authorized"):
        capability.compare_and_swap(
            root_fingerprint=ROOT, expected_sequence=0,
            expected_snapshot_sha256=None, new_sequence=1,
            new_snapshot_sha256=DIGEST,
        )
    assert anchor.cas_calls == 0


def test_live_root_grant_removal_blocks_existing_capability():
    anchor = SpyAnchor()
    auth = make_registry()
    capability = issue(auth, anchor)
    auth._credentials["worker"] = PrincipalCredential(
        token_sha256=hashlib.sha256(TOKEN.encode()).hexdigest(),
        scopes=frozenset({"read", "advance"}),
        root_fingerprints=frozenset({OTHER_ROOT}),
    )
    with pytest.raises(ApprovalPolicyAnchorError, match="not authorized for this root"):
        capability.read_head(root_fingerprint=ROOT)
    assert anchor.read_calls == 0


def test_anchor_read_outage_does_not_return_fabricated_head():
    anchor = SpyAnchor(fail_read=True)
    capability = issue(make_registry(), anchor)
    with pytest.raises(RuntimeError, match="injected read outage"):
        capability.read_head(root_fingerprint=ROOT)
    assert anchor.read_calls == 1


def test_anchor_cas_outage_does_not_report_success():
    anchor = SpyAnchor(fail_cas=True)
    capability = issue(make_registry(), anchor)
    with pytest.raises(RuntimeError, match="injected CAS outage"):
        capability.compare_and_swap(
            root_fingerprint=ROOT, expected_sequence=0,
            expected_snapshot_sha256=None, new_sequence=1,
            new_snapshot_sha256=DIGEST,
        )
    assert anchor.cas_calls == 1
    assert anchor.head == {"sequence": 0, "snapshot_sha256": None}


def test_false_cas_is_preserved_as_conflict_not_success():
    anchor = SpyAnchor()
    anchor.head = {"sequence": 2, "snapshot_sha256": DIGEST}
    capability = issue(make_registry(), anchor)
    assert not capability.compare_and_swap(
        root_fingerprint=ROOT, expected_sequence=0,
        expected_snapshot_sha256=None, new_sequence=1,
        new_snapshot_sha256="d" * 64,
    )
    assert anchor.head == {"sequence": 2, "snapshot_sha256": DIGEST}


def test_registry_defensively_copies_initial_credential_mapping():
    anchor = SpyAnchor()
    original = {
        "worker": PrincipalCredential(
            token_sha256=hashlib.sha256(TOKEN.encode()).hexdigest(),
            scopes=frozenset({"read"}),
            root_fingerprints=frozenset({ROOT}),
        )
    }
    auth = AnchorAuthorizationRegistry(original)
    original.clear()
    capability = issue(auth, anchor)
    assert capability.read_head(root_fingerprint=ROOT)["sequence"] == 0
