"""M56: review scientific reproduction evidence supplied by a human reviewer.

This module does not authenticate identities or verify signatures. Review
records must be supplied through an independently trusted process.
"""
from dataclasses import dataclass
from m55_attestation import assess


@dataclass(frozen=True)
class Review:
    manifest: str
    reviewer: str
    independence_confirmed: bool
    evidence_reviewed: bool
    decision: str


def review_reproduction(manifest, runs, review, revoked=()):
    """Evaluate a supplied review without asserting identity authenticity."""
    from m55_attestation import manifest_id
    gate = assess(manifest, runs, revoked)
    if gate.status != "CANDIDATE_REPRODUCTION":
        return gate.status
    if not isinstance(review, Review):
        return "REVIEW_REQUIRED"
    if review.manifest != manifest_id(manifest):
        return "REVIEW_REQUIRED"
    if not isinstance(review.reviewer, str) or not review.reviewer.strip():
        return "REVIEW_REQUIRED"
    if any(r.operator == review.reviewer for r in runs):
        return "REVIEW_REQUIRED"
    if review.decision == "REJECT":
        return "REJECTED"
    if (review.decision != "APPROVE" or review.independence_confirmed is not True
            or review.evidence_reviewed is not True):
        return "REVIEW_REQUIRED"
    return "REVIEWED_CANDIDATE"
