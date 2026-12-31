"""Evidence-gated human semantic review for noncanonical UEM-Ω candidates."""
from __future__ import annotations
from dataclasses import asdict, dataclass
import hashlib, json, re
from typing import Any
from uem_omega_event_intake import EventCandidate, verify_record_digest

DECISIONS = {"ACCEPT", "REJECT", "REVALIDATE", "ESCALATE"}
CANONICAL_ID = re.compile(r"E[0-9]{3}\Z")
COMMIT_SHA = re.compile(r"[0-9a-f]{40}\Z")

class SemanticReviewError(ValueError):
    """Raised when a review request fails its governance contract."""

@dataclass(frozen=True)
class SemanticReview:
    review_id: str
    candidate_id: str
    candidate_digest: str
    proposed_canonical_event_id: str | None
    decision: str
    reviewer_id: str
    rationale: str
    evidence_refs: tuple[str, ...]
    tested_commit_sha: str
    human_approval_confirmed: bool
    mapping_status: str
    coverage_status: str = "NOT_ASSESSED"
    canonical_catalog_mutated: bool = False
    record_sha256: str = ""

    def to_dict(self) -> dict[str, Any]:
        value = asdict(self)
        value["evidence_refs"] = list(self.evidence_refs)
        return value

def _text(value: Any, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise SemanticReviewError(f"{field} must be a non-empty string")
    return value.strip()

def review_candidate(candidate: EventCandidate, *, canonical_event_ids: set[str] | frozenset[str],
                     decision: str, reviewer_id: str, rationale: str,
                     evidence_refs: list[str], tested_commit_sha: str,
                     proposed_canonical_event_id: str | None = None,
                     human_approval_confirmed: bool) -> SemanticReview:
    """Create a human review record; never mutate the canonical catalog."""
    if not isinstance(candidate, EventCandidate) or not verify_record_digest(candidate):
        raise SemanticReviewError("candidate must be a valid, untampered intake record")
    if candidate.disposition != "REVIEW_REQUIRED":
        raise SemanticReviewError("only REVIEW_REQUIRED candidates may enter semantic review")
    if not isinstance(canonical_event_ids, (set, frozenset)) or any(
        not isinstance(item, str) or not CANONICAL_ID.fullmatch(item) for item in canonical_event_ids
    ):
        raise SemanticReviewError("canonical_event_ids must contain canonical E### identifiers")
    if not isinstance(decision, str) or decision not in DECISIONS:
        raise SemanticReviewError(f"decision must be one of {sorted(DECISIONS)}")
    reviewer, reason = _text(reviewer_id, "reviewer_id"), _text(rationale, "rationale")
    if not isinstance(evidence_refs, list) or not evidence_refs or any(
        not isinstance(item, str) or not item.strip() for item in evidence_refs
    ):
        raise SemanticReviewError("evidence_refs must be a non-empty list of non-empty strings")
    refs = tuple(item.strip() for item in evidence_refs)
    if len(refs) != len(set(refs)):
        raise SemanticReviewError("evidence_refs must be unique")
    if not set(candidate.evidence_refs).issubset(set(refs)):
        raise SemanticReviewError("review must retain every candidate evidence reference")
    if not isinstance(tested_commit_sha, str) or not COMMIT_SHA.fullmatch(tested_commit_sha):
        raise SemanticReviewError("tested_commit_sha must be a full 40-character lowercase SHA")
    if human_approval_confirmed is not True:
        raise SemanticReviewError("explicit human approval confirmation is required")
    if decision == "ACCEPT" and candidate.candidate_class in {"UNKNOWN", "EMERGENT", "ADVERSARIAL"}:
        raise SemanticReviewError("unresolved candidate semantics cannot be accepted")
    if decision == "ACCEPT":
        if not isinstance(proposed_canonical_event_id, str) or not CANONICAL_ID.fullmatch(proposed_canonical_event_id):
            raise SemanticReviewError("ACCEPT requires an explicit canonical E### target")
        if proposed_canonical_event_id not in canonical_event_ids:
            raise SemanticReviewError("proposed canonical event ID must already exist")
    elif proposed_canonical_event_id is not None:
        raise SemanticReviewError("only ACCEPT may nominate a proposed canonical event ID")
    status = {
        "ACCEPT": "HUMAN_REVIEW_APPROVED_PROPOSED_MAPPING",
        "REJECT": "HUMAN_REVIEW_REJECTED_PROPOSED_MAPPING",
        "REVALIDATE": "HUMAN_REVIEW_REVALIDATION_REQUIRED",
        "ESCALATE": "HUMAN_REVIEW_ESCALATED",
    }[decision]
    record = SemanticReview(
        review_id=f"review:{candidate.candidate_id.removeprefix('candidate:')}",
        candidate_id=candidate.candidate_id, candidate_digest=candidate.record_sha256,
        proposed_canonical_event_id=proposed_canonical_event_id, decision=decision, reviewer_id=reviewer,
        rationale=reason, evidence_refs=refs, tested_commit_sha=tested_commit_sha,
        human_approval_confirmed=True, mapping_status=status,
    )
    serialized = json.dumps(record.to_dict(), sort_keys=True, separators=(",", ":"))
    return SemanticReview(**{**asdict(record), "record_sha256": hashlib.sha256(serialized.encode()).hexdigest()})

def verify_review_digest(review: SemanticReview) -> bool:
    """Verify record integrity, not reviewer identity or signature."""
    if not isinstance(review, SemanticReview) or not review.record_sha256:
        return False
    unsigned = SemanticReview(**{**asdict(review), "record_sha256": ""})
    serialized = json.dumps(unsigned.to_dict(), sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(serialized.encode()).hexdigest() == review.record_sha256
