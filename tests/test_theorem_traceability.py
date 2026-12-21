import pytest

from imia.formal_verification import register_formal_check
from imia.proof_registry import Assumption, Claim, ProofRegistry
from imia.theorem_traceability import register_theorem_claim_mapping


def _registry(claim_statement="For every natural n, n + 0 = n"):
    registry = ProofRegistry(
        claims=[Claim("claim-1", claim_statement, "PROPOSED")],
        assumptions=[Assumption("A1", "n is a natural number")],
    )
    record = {
        "theorem_name": "IMIA.nat_add_zero",
        "theorem_statement": "For every natural n, n + 0 = n",
        "proof_artifact": {"sha256": "b" * 64},
        "execution": {"formal_check_status": "FORMAL_CHECK_PASSED"},
    }
    return register_formal_check(
        registry, "claim-1", record, evidence_id="lean-1"
    )


def _review(registry, **overrides):
    args = {
        "review_id": "mapping-1",
        "claim_id": "claim-1",
        "formal_check_id": "lean-1",
        "decision": "APPROVED",
        "reviewer": "reviewer@example.org",
        "review_record_id": "review-log-001",
        "mapping_rationale": "The registered proposition and Lean declaration match.",
        "assumption_ids": ("A1",),
    }
    args.update(overrides)
    return register_theorem_claim_mapping(registry, **args)


def test_approved_mapping_requires_exact_statement_after_whitespace_folding():
    registry = _registry("For every natural n, n + 0 = n")
    updated = _review(registry)
    review = updated.traceability_reviews[0]
    assert review.statement_match is True
    assert review.decision == "APPROVED"
    assert updated.claims[0].status == "PROPOSED"
    assert "mapping-1" in updated.claims[0].evidence_ids
    assert registry.traceability_reviews == []
    assert updated.validate() == []


def test_whitespace_only_difference_is_normalized_but_not_semantic_proof():
    registry = _registry("For every natural n,  n + 0 = n")
    updated = _review(registry)
    assert updated.traceability_reviews[0].statement_match
    assert updated.claims[0].status == "PROPOSED"


def test_mismatched_statement_cannot_be_approved():
    registry = _registry("For every integer n, n + 0 = n")
    with pytest.raises(ValueError, match="mismatched statements"):
        _review(registry)


def test_mismatched_statement_can_be_flagged_for_human_review():
    registry = _registry("For every integer n, n + 0 = n")
    updated = _review(registry, decision="NEEDS_REVIEW")
    assert updated.traceability_reviews[0].statement_match is False
    assert updated.traceability_reviews[0].decision == "NEEDS_REVIEW"


def test_assumption_mapping_and_formal_check_link_are_validated():
    registry = _registry()
    with pytest.raises(ValueError, match="unknown assumption"):
        _review(registry, assumption_ids=("missing",))
    with pytest.raises(KeyError, match="unknown claim"):
        _review(registry, claim_id="other")


def test_traceability_review_round_trips_and_is_preserved_on_invalidation():
    registry = _registry()
    reviewed = _review(registry)
    restored = ProofRegistry.from_dict(reviewed.to_dict())
    assert restored.to_dict() == reviewed.to_dict()
    assert restored.invalidate_downstream("claim-1").traceability_reviews == restored.traceability_reviews


def test_review_requires_reviewer_rationale_and_unique_id():
    registry = _registry()
    with pytest.raises(ValueError, match="reviewer"):
        _review(registry, reviewer=" ")
    reviewed = _review(registry)
    with pytest.raises(ValueError, match="duplicate"):
        _review(reviewed)
