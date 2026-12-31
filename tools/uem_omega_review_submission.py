"""Authenticated UEM-Ω review authorization receipts; no catalog or TECT-X action."""
from __future__ import annotations

from dataclasses import asdict, dataclass
import hashlib
import json
from pathlib import Path

from uem_omega_semantic_review import SemanticReview, verify_review_digest
from uem_omega_signed_review_auth import verify_signed_review


@dataclass(frozen=True)
class ReviewAuthorizationReceipt:
    schema: str
    review_id: str
    review_digest: str
    reviewer_id: str
    reviewer_key_id: str
    decision: str
    tested_commit_sha: str
    verification_time: str
    authorization_status: str
    canonical_catalog_mutated: bool
    tect_x_decision: str
    receipt_sha256: str = ""

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


def authorize_signed_review(
    review: SemanticReview,
    *,
    key_id: str,
    signature_hex: str,
    registry_path: str | Path,
    verification_time: str,
) -> ReviewAuthorizationReceipt:
    """Verify an enrolled-key signature and emit a digest-bound authorization receipt."""
    if not verify_review_digest(review):
        raise ValueError("review must be an untampered semantic review")
    verify_signed_review(
        review, key_id=key_id, signature_hex=signature_hex,
        registry_path=registry_path, verification_time=verification_time,
    )
    receipt = ReviewAuthorizationReceipt(
        schema="imia.uem_omega.review_authorization_receipt.v1",
        review_id=review.review_id,
        review_digest=review.record_sha256,
        reviewer_id=review.reviewer_id,
        reviewer_key_id=key_id,
        decision=review.decision,
        tested_commit_sha=review.tested_commit_sha,
        verification_time=verification_time,
        authorization_status="AUTHENTICATED_ENROLLED_KEY",
        canonical_catalog_mutated=False,
        tect_x_decision="NOT_ISSUED",
    )
    payload = json.dumps(
        receipt.to_dict(), sort_keys=True, separators=(",", ":")
    ).encode("utf-8")
    return ReviewAuthorizationReceipt(
        **{**receipt.to_dict(), "receipt_sha256": hashlib.sha256(payload).hexdigest()}
    )


def verify_authorization_receipt(receipt: ReviewAuthorizationReceipt) -> bool:
    """Check receipt integrity and enforce its non-promotion boundary."""
    if not isinstance(receipt, ReviewAuthorizationReceipt) or not receipt.receipt_sha256:
        return False
    if (
        receipt.schema != "imia.uem_omega.review_authorization_receipt.v1"
        or receipt.authorization_status != "AUTHENTICATED_ENROLLED_KEY"
        or receipt.canonical_catalog_mutated is not False
        or receipt.tect_x_decision != "NOT_ISSUED"
    ):
        return False
    unsigned = ReviewAuthorizationReceipt(
        **{**receipt.to_dict(), "receipt_sha256": ""}
    )
    payload = json.dumps(
        unsigned.to_dict(), sort_keys=True, separators=(",", ":")
    ).encode("utf-8")
    return hashlib.sha256(payload).hexdigest() == receipt.receipt_sha256
