"""Attach bounded predicate checks to candidate identities, not proof certificates."""
from dataclasses import asdict
from imia.finite_lemma_check import check_finite
from imia.lemma_review import Review


def review_candidate(candidate: Review, *, expected_id: str, domains,
                     hypothesis, conclusion, limit=10000) -> dict:
    """Run caller-supplied predicates for a specifically identified candidate.

    The caller is responsible for the semantic correspondence of predicates
    to the statement. This function does not certify that correspondence.
    """
    if candidate.candidate_id != expected_id:
        raise ValueError("candidate identity mismatch")
    if candidate.status not in {"PROPOSED", "UNDER_REVIEW", "REJECTED", "INCONCLUSIVE"}:
        raise ValueError("unsupported candidate status")
    result = check_finite(domains, hypothesis, conclusion, limit=limit)
    return {
        "candidate_id": candidate.candidate_id,
        "problem_id": candidate.problem_id,
        "statement": candidate.statement,
        "review_status": candidate.status,
        "finite_check": asdict(result),
        "semantic_alignment": "REQUIRES_INDEPENDENT_REVIEW",
        "proof_validity": "NOT_ASSESSED",
    }
