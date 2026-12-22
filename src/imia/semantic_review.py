"""Human semantic review records; never a proof verification result."""
from dataclasses import dataclass
from typing import Literal
from .statement_correspondence import StatementStructure, compare_statements

Decision = Literal["ACCEPTED", "REJECTED", "INCONCLUSIVE"]


@dataclass(frozen=True)
class SemanticReview:
    obligation_id: str
    original: StatementStructure
    formal: StatementStructure
    reviewer: str
    justification: str
    decision: Decision
    unresolved: tuple[str, ...] = ()

    def __post_init__(self):
        if not all(s.strip() for s in (self.obligation_id, self.reviewer, self.justification)):
            raise ValueError("obligation, reviewer and justification required")
        if self.decision not in ("ACCEPTED", "REJECTED", "INCONCLUSIVE"):
            raise ValueError("invalid decision")
        if any(not s.strip() for s in self.unresolved):
            raise ValueError("empty discrepancy")
        if self.decision == "ACCEPTED" and self.unresolved:
            raise ValueError("acceptance requires no unresolved discrepancies")


def review_status(review: SemanticReview, obligation_id: str,
                  original: StatementStructure, formal: StatementStructure) -> str:
    """A changed identity or statement makes a prior review stale."""
    if (review.obligation_id, review.original, review.formal) != (obligation_id, original, formal):
        return "STALE"
    return review.decision


def assess_review(review: SemanticReview, obligation_id: str,
                  original: StatementStructure, formal: StatementStructure) -> dict:
    correspondence = compare_statements(obligation_id, original, formal)
    return {"semantic_status": review_status(review, obligation_id, original, formal),
            "literal_discrepancies": correspondence.discrepancies,
            "proof_validity": "NOT_ASSESSED"}
