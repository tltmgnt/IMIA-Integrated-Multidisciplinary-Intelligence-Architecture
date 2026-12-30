from __future__ import annotations

import hashlib
import threading
import time
from collections.abc import Mapping
from typing import Any

import pytest

from imia.approval_policy_anchor import ApprovalPolicyAnchorError
from imia.approval_policy_anchor_auth import (
    AnchorAuthorizationRegistry,
    PrincipalCredential,
)

ROOT = "a" * 64
TOKEN = "fi027-test-token-with-at-least-32-bytes"


class BlockingAnchor:
    def __init__(self) -> None:
        self.entered = threading.Event()
        self.release = threading.Event()

    def read_head(self, *, root_fingerprint: str) -> Mapping[str, Any]:
        self.entered.set()
        if not self.release.wait(timeout=5):
            raise TimeoutError("test did not release blocked anchor read")
        return {"sequence": 0, "snapshot_sha256": None}

    def compare_and_swap(
        self,
        *,
        root_fingerprint: str,
        expected_sequence: int,
        expected_snapshot_sha256: str | None,
        new_sequence: int,
        new_snapshot_sha256: str,
    ) -> bool:
        return False


def make_registry() -> AnchorAuthorizationRegistry:
    return AnchorAuthorizationRegistry({
        "worker": PrincipalCredential(
            token_sha256=hashlib.sha256(TOKEN.encode()).hexdigest(),
            scopes=frozenset({"read", "advance"}),
            root_fingerprints=frozenset({ROOT}),
        )
    })


def test_revocation_waits_for_inflight_anchor_operation_and_blocks_next_call():
    registry = make_registry()
    anchor = BlockingAnchor()
    capability = registry.authorize(
        principal="worker",
        bearer_token=TOKEN,
        root_fingerprint=ROOT,
        anchor=anchor,
    )
    operation_errors: list[BaseException] = []
    operation = threading.Thread(
        target=lambda: capability.read_head(root_fingerprint=ROOT)
    )
    operation.start()
    assert anchor.entered.wait(timeout=2)

    revoked = threading.Event()
    revoker = threading.Thread(
        target=lambda: (registry.revoke("worker"), revoked.set())
    )
    revoker.start()
    # The protected operation owns the registry lock until the anchor returns.
    time.sleep(0.05)
    assert not revoked.is_set()

    anchor.release.set()
    operation.join(timeout=2)
    revoker.join(timeout=2)
    assert not operation.is_alive()
    assert not revoker.is_alive()
    assert revoked.is_set()

    with pytest.raises(ApprovalPolicyAnchorError, match="authentication failed"):
        capability.read_head(root_fingerprint=ROOT)


def test_concurrent_revocations_are_idempotent():
    registry = make_registry()
    threads = [
        threading.Thread(target=registry.revoke, args=("worker",))
        for _ in range(8)
    ]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=2)
        assert not thread.is_alive()

    anchor = BlockingAnchor()
    with pytest.raises(ApprovalPolicyAnchorError, match="authentication failed"):
        registry.authorize(
            principal="worker",
            bearer_token=TOKEN,
            root_fingerprint=ROOT,
            anchor=anchor,
        )
