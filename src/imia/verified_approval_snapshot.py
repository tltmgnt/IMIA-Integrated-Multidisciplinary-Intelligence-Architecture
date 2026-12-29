"""Gate approval reconciliation on complete, integrity-checked store reads.

The caller must obtain and verify snapshots using each store's authoritative
reader. This module does not open databases or treat a missing receipt as proof
of absence unless the caller attests that the read is complete and verified.
"""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from imia.approval_outcome_reconciliation import classify_approval_outcome


def reconcile_verified_approval_snapshots(
    approval_id: str,
    *,
    consumption_receipt: Mapping[str, Any] | None,
    transition_receipt: Mapping[str, Any] | None,
    consumption_read_complete: bool,
    consumption_integrity_verified: bool,
    transition_read_complete: bool,
    transition_integrity_verified: bool,
) -> dict[str, Any]:
    """Reconcile receipts only when both source snapshots are complete/verified.

    Completeness and integrity flags are caller attestations from authoritative
    store readers, not cryptographic proof supplied by this function.
    """
    flags = {
        "consumption_read_complete": consumption_read_complete,
        "consumption_integrity_verified": consumption_integrity_verified,
        "transition_read_complete": transition_read_complete,
        "transition_integrity_verified": transition_integrity_verified,
    }
    if any(type(value) is not bool for value in flags.values()):
        raise TypeError("snapshot assurance flags must be booleans")

    incomplete = [name for name, value in flags.items() if not value]
    if incomplete:
        return {
            "approval_id": approval_id,
            "status": "INSUFFICIENT_READ_ASSURANCE",
            "recommended_action": "RETRY_AUTHORITATIVE_READ_OR_QUARANTINE",
            "missing_assurance": incomplete,
            "storage_mutated": False,
            "retry_authorized": False,
            "evidence_promoted": False,
            "scientific_truth_established": False,
        }

    result = classify_approval_outcome(
        approval_id,
        consumption_receipt=consumption_receipt,
        transition_receipt=transition_receipt,
    )
    return {
        **result,
        "status": result["status"],
        "missing_assurance": [],
        "snapshot_assurance": "COMPLETE_AND_INTEGRITY_VERIFIED_BY_CALLER",
    }
