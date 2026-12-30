"""External monotonic-anchor contract and crash-recoverable policy acceptance.

An adapter is security-critical: its compare-and-swap must be atomic, durable,
authenticated, and rollback-resistant in the deployment threat model. This
module defines and enforces the protocol; it does not pretend SQLite or an
in-process object is a production hardware/KMS anchor.
"""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Protocol, runtime_checkable

from imia.approval_policy import (
    ApprovalPolicyError,
    verify_signed_approval_policy_snapshot,
)
from imia.approval_policy_state import (
    ApprovalPolicyStateError,
    _root_fingerprint,
    _validate_external_pin,
    accept_signed_approval_policy_snapshot,
    read_approval_policy_head,
)


class ApprovalPolicyAnchorError(RuntimeError):
    """External anchor unavailable, inconsistent, or unable to advance."""


@runtime_checkable
class ApprovalPolicyMonotonicAnchor(Protocol):
    """Required contract for a host-provided independent monotonic anchor."""

    def read_head(self, *, root_fingerprint: str) -> Mapping[str, Any]:
        """Return {'sequence': int, 'snapshot_sha256': str | None}."""

    def compare_and_swap(
        self,
        *,
        root_fingerprint: str,
        expected_sequence: int,
        expected_snapshot_sha256: str | None,
        new_sequence: int,
        new_snapshot_sha256: str,
    ) -> bool:
        """Atomically advance exactly the expected head; never permit rollback."""


def _head(value: Any, label: str) -> tuple[int, str | None]:
    if not isinstance(value, Mapping):
        raise ApprovalPolicyAnchorError(f"{label} must return a mapping")
    sequence = value.get("sequence")
    digest = value.get("snapshot_sha256")
    try:
        _validate_external_pin(sequence, digest)
    except ApprovalPolicyStateError as exc:
        raise ApprovalPolicyAnchorError(f"{label} returned an invalid head: {exc}") from exc
    return sequence, digest


def accept_policy_with_monotonic_anchor(
    *,
    anchor: ApprovalPolicyMonotonicAnchor,
    database: str,
    snapshot: Mapping[str, Any],
    trusted_root_public_key: Any,
    verification_time: str,
    expected_anchor_sequence: int,
    expected_anchor_sha256: str | None,
) -> dict[str, Any]:
    """Advance independent anchor first, then local SQLite; safely retry crashes.

    If a process crashes after the external CAS but before local commit, retrying
    the same signed snapshot observes the already-advanced anchor and completes
    the local commit. A different snapshot or any divergent head fails closed.
    """
    if not isinstance(anchor, ApprovalPolicyMonotonicAnchor):
        raise TypeError("anchor must implement read_head and compare_and_swap")
    _validate_external_pin(expected_anchor_sequence, expected_anchor_sha256)
    verified = verify_signed_approval_policy_snapshot(
        snapshot=snapshot,
        trusted_root_public_key=trusted_root_public_key,
        verification_time=verification_time,
        minimum_sequence=expected_anchor_sequence + 1,
        expected_previous_snapshot_sha256=expected_anchor_sha256,
    )
    root_fingerprint = _root_fingerprint(trusted_root_public_key)
    target = (verified.sequence, verified.snapshot_sha256)
    expected = (expected_anchor_sequence, expected_anchor_sha256)
    try:
        # Validate local state before mutating the independent anchor. A stale,
        # deleted, or restored local database must never cause the anchor to
        # advance to a successor that this local store cannot commit.
        local = read_approval_policy_head(
            database=database, trusted_root_public_key=trusted_root_public_key
        )
        local_head = (local["sequence"], local["snapshot_sha256"])
        if local_head not in (expected, target):
            raise ApprovalPolicyAnchorError(
                "local SQLite head is neither predecessor nor exact retry target"
            )

        observed = _head(
            anchor.read_head(root_fingerprint=root_fingerprint),
            "anchor.read_head",
        )
        if observed == expected:
            advanced = anchor.compare_and_swap(
                root_fingerprint=root_fingerprint,
                expected_sequence=expected[0],
                expected_snapshot_sha256=expected[1],
                new_sequence=target[0],
                new_snapshot_sha256=target[1],
            )
            if not advanced:
                observed = _head(
                    anchor.read_head(root_fingerprint=root_fingerprint),
                    "anchor.read_head after compare-and-swap",
                )
                if observed != target:
                    raise ApprovalPolicyAnchorError(
                        "anchor compare-and-swap lost a race; observed head diverged"
                    )
        elif observed != target:
            raise ApprovalPolicyAnchorError(
                "external anchor does not match expected predecessor or exact retry target"
            )

        if local_head == expected:
            local_result = accept_signed_approval_policy_snapshot(
                database=database,
                snapshot=snapshot,
                trusted_root_public_key=trusted_root_public_key,
                verification_time=verification_time,
                pinned_head_sequence=expected[0],
                pinned_head_sha256=expected[1],
            )
        elif local_head == target:
            local_result = {
                "accepted": True,
                "already_current": True,
                "sequence": target[0],
                "snapshot_sha256": target[1],
            }
        else:
            raise ApprovalPolicyAnchorError(
                "local SQLite head is neither predecessor nor exact retry target"
            )
    except ApprovalPolicyAnchorError:
        raise
    except (ApprovalPolicyError, ApprovalPolicyStateError):
        raise
    except Exception as exc:
        raise ApprovalPolicyAnchorError(
            f"external anchor or local commit failed: {exc}"
        ) from exc

    return {
        "accepted": True,
        "sequence": target[0],
        "snapshot_sha256": target[1],
        "anchor_head": {"sequence": target[0], "snapshot_sha256": target[1]},
        "local_state": local_result,
        "external_anchor_advanced_or_confirmed": True,
        "crash_retry_supported_for_exact_snapshot": True,
        "anchor_security_depends_on_adapter_contract": True,
        "production_anchor_attested": False,
    }
