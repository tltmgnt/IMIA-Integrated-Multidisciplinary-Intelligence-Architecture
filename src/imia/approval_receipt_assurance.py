"""Read-only adapter from Module 14.16 to IMIA assurance reporting.

The adapter delegates cryptographic verification to the host-configured
DurableApprovalConsumptionGuard. It never receives or exposes key bytes.
"""
from __future__ import annotations

import sqlite3
from dataclasses import dataclass, field

from imia.durable_approval_guard import DurableApprovalConsumptionGuard


# In-process provenance marker: prevents accidental construction of a trusted
# result by ordinary callers. This is not a security boundary against hostile
# code executing in the same Python process.
_VERIFIED_RECEIPT_TOKEN = object()


@dataclass(frozen=True)
class ApprovalReceiptVerification:
    approval_id: str
    status: str
    receipt: dict[str, object] | None = None
    detail: str = ""
    _verification_token: object | None = field(default=None, repr=False, compare=False)


def is_adapter_verified_receipt(result: ApprovalReceiptVerification) -> bool:
    """Return whether this result was issued by this module's verifier."""
    return (
        isinstance(result, ApprovalReceiptVerification)
        and result._verification_token is _VERIFIED_RECEIPT_TOKEN
    )


def verify_durable_approval_receipt(
    guard: DurableApprovalConsumptionGuard,
    approval_id: str,
) -> ApprovalReceiptVerification:
    """Verify one durable receipt through the guard's authoritative read path.

    AUTHENTICATED means verified_lookup succeeded with host-provisioned HMAC
    authentication configured. NOT_PRESENT is returned only after verified_lookup
    completes its database integrity check. Legacy unsigned rows are
    UNAUTHENTICATED. Storage/integrity/HMAC failures fail closed as VERIFICATION_FAILED.
    """
    if not isinstance(guard, DurableApprovalConsumptionGuard):
        raise TypeError("guard must be a DurableApprovalConsumptionGuard")
    if not isinstance(approval_id, str) or not approval_id.strip():
        raise ValueError("approval_id is required")
    try:
        receipt = guard.verified_lookup(approval_id)
    except (sqlite3.DatabaseError, OSError, TypeError, ValueError, OverflowError) as exc:
        return ApprovalReceiptVerification(
            approval_id=approval_id,
            status="VERIFICATION_FAILED",
            detail=type(exc).__name__,
            _verification_token=_VERIFIED_RECEIPT_TOKEN,
        )
    if receipt is None:
        return ApprovalReceiptVerification(
            approval_id=approval_id,
            status="NOT_PRESENT",
            detail="verified authoritative lookup found no receipt",
            _verification_token=_VERIFIED_RECEIPT_TOKEN,
        )
    if not guard.receipt_authentication_configured:
        return ApprovalReceiptVerification(
            approval_id=approval_id,
            status="UNAUTHENTICATED",
            receipt=dict(receipt),
            detail="receipt read succeeded without host-provisioned HMAC authentication",
            _verification_token=_VERIFIED_RECEIPT_TOKEN,
        )
    return ApprovalReceiptVerification(
        approval_id=approval_id,
        status="AUTHENTICATED",
        receipt=dict(receipt),
        detail="verified_lookup accepted the receipt using host-provisioned HMAC authentication",
        _verification_token=_VERIFIED_RECEIPT_TOKEN,
    )
