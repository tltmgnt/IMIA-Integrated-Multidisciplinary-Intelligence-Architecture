"""Read-only reconciliation of durable approval claims and TECT outcomes.

This module classifies observations from two independent stores. It does not
repair either store, authorize retries, or infer scientific validity.
"""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any


def classify_approval_outcome(
    approval_id: str,
    *,
    consumption_receipt: Mapping[str, Any] | None,
    transition_receipt: Mapping[str, Any] | None,
) -> dict[str, Any]:
    """Classify cross-store observations without mutating either store.

    A transition receipt must expose approval_id and request_digest. A durable
    consumption receipt must expose the same fields. Absence is not proof that
    an operation never happened; callers must use a verified, complete read.
    """
    if not isinstance(approval_id, str) or not approval_id.strip():
        raise ValueError("approval_id is required")

    for name, receipt in (
        ("consumption_receipt", consumption_receipt),
        ("transition_receipt", transition_receipt),
    ):
        if receipt is not None and not isinstance(receipt, Mapping):
            raise TypeError(f"{name} must be a mapping or None")

    if consumption_receipt is not None:
        if consumption_receipt.get("approval_id") != approval_id:
            raise ValueError("consumption receipt approval_id mismatch")
        digest = consumption_receipt.get("request_digest")
        if not _valid_digest(digest):
            raise ValueError("consumption receipt request_digest is invalid")

    if transition_receipt is not None:
        if transition_receipt.get("approval_id") != approval_id:
            raise ValueError("transition receipt approval_id mismatch")
        transition_digest = transition_receipt.get("request_digest")
        if not _valid_digest(transition_digest):
            raise ValueError("transition receipt request_digest is invalid")

    if consumption_receipt is None and transition_receipt is None:
        status = "NO_DURABLE_OBSERVATION"
        action = "REQUIRE_AUTHORITATIVE_READ_BEFORE_RETRY"
    elif consumption_receipt is not None and transition_receipt is None:
        status = "CONSUMED_WITHOUT_TRANSITION"
        action = "KEEP_CONSUMED_REQUIRE_NEW_APPROVAL"
    elif consumption_receipt is None and transition_receipt is not None:
        status = "TRANSITION_WITHOUT_CONSUMPTION"
        action = "QUARANTINE_READ_ONLY"
    elif consumption_receipt["request_digest"] != transition_receipt["request_digest"]:
        status = "REQUEST_DIGEST_CONFLICT"
        action = "QUARANTINE_READ_ONLY"
    else:
        status = "CONSISTENT_CONSUMPTION_AND_TRANSITION"
        action = "NO_REPAIR_REQUIRED"

    return {
        "approval_id": approval_id,
        "status": status,
        "recommended_action": action,
        "storage_mutated": False,
        "retry_authorized": False,
        "evidence_promoted": False,
        "scientific_truth_established": False,
    }


def _valid_digest(value: object) -> bool:
    return (
        isinstance(value, str)
        and len(value) == 64
        and all(character in "0123456789abcdef" for character in value)
    )
