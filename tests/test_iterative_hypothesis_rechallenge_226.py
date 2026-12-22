"""Synthetic tests for Milestone 226 convergence tracking."""
from dataclasses import replace
import pytest
from imia.hypothesis_refinement_225 import (
    HypothesisRefinementPortfolio, RefinementAssessment, _digest as digest,
)
from imia.iterative_hypothesis_rechallenge_226 import (
    RechallengeSubmission, build_rechallenge_convergence_portfolio,
    validate_rechallenge_convergence_portfolio,
)


def refinement():
    a = RefinementAssessment("H1", "riemann_hypothesis", "COUNTEREXAMPLE_FOUND",
        "REVISE", "REVISED_PENDING_RECHALLENGE", (), (), "Revised statement",
        "Restricted scope", ("ce-1",), (), "Boundary test", "researcher",
        "Fresh independent challenge required.")
    fields = dict(source_discovery_sha256="a"*64, source_challenge_sha256="b"*64,
        assessments=(a,), revision_required_ids=("H1",), revised_ids=("H1",),
        withdrawn_ids=(), deferred_ids=(), missing_refinement_ids=(),
        proof_validity="NOT_VERIFIED", theorem_resolution="NOT_ASSESSED",
        claim_state_mutated=False)
    return HypothesisRefinementPortfolio(**fields, portfolio_sha256=digest(fields))


def submission(**changes):
    x = dict(hypothesis_id="H1", lineage_id="L1", iteration=1,
        parent_cycle_sha256="0"*64, prior_revision_sha256="1"*64,
        revised_statement="Candidate revision one", revised_scope="Domain D",
        revised_assumptions=("A1",), challenge_outcome="SURVIVES_CHALLENGE",
        challenge_protocol_ref="protocol-1", independent_reviewer_ref="reviewer-2",
        independence_attestation_ref="attest-2", evidence_refs=("evidence-1",),
        counterexample_refs=(), assumption_failure_refs=(), unresolved_gap_refs=("gap-1",),
        human_decision="STABILIZED_FOR_REVIEW", human_rationale="Fresh challenge survived.",
        recorded_at="2026-12-22T00:00:00Z")
    x.update(changes)
    return RechallengeSubmission(**x)


def test_surviving_challenge_requires_human_stabilization_and_is_not_proof():
    p = build_rechallenge_convergence_portfolio(refinement(), (submission(),))
    assert p.stabilized_for_review_ids == ("H1",)
    assert p.proof_validity == "NOT_VERIFIED"
    assert validate_rechallenge_convergence_portfolio(p)


def test_adverse_outcome_requires_rechallenge():
    p = build_rechallenge_convergence_portfolio(refinement(), (submission(
        challenge_outcome="COUNTEREXAMPLE_FOUND", counterexample_refs=("ce-2",),
        human_decision="CONTINUE", human_rationale="Revise again."),))
    assert p.assessments[0].status == "RECHALLENGE_REQUIRED"


def test_counterexample_outcome_requires_reference():
    with pytest.raises(ValueError):
        submission(challenge_outcome="COUNTEREXAMPLE_FOUND").validate()


def test_assumption_failure_requires_reference():
    with pytest.raises(ValueError):
        submission(challenge_outcome="ASSUMPTION_FAILURE").validate()


def test_stabilization_requires_surviving_challenge():
    with pytest.raises(ValueError):
        submission(challenge_outcome="INCONCLUSIVE").validate()


def test_blocked_challenge_cannot_be_stabilized():
    with pytest.raises(ValueError):
        submission(challenge_outcome="BLOCKED").validate()


def test_missing_rechallenge_reported():
    p = build_rechallenge_convergence_portfolio(refinement(), ())
    assert p.missing_rechallenge_ids == ("H1",)


def test_duplicate_lineage_iteration_rejected():
    with pytest.raises(ValueError):
        build_rechallenge_convergence_portfolio(refinement(), (submission(), submission()))


def test_iteration_budget_enforced():
    with pytest.raises(ValueError):
        build_rechallenge_convergence_portfolio(refinement(), (submission(iteration=13),))


def test_non_progress_detected_for_repeated_revision():
    first = submission(human_decision="CONTINUE", human_rationale="Continue.",
                       challenge_outcome="COUNTEREXAMPLE_FOUND", counterexample_refs=("ce-1",))
    # A repeated revision digest and repeated counterexample are deliberately supplied.
    cycle = digest((first, "RECHALLENGE_REQUIRED",
                    digest(("H1", first.revised_statement, first.revised_scope, first.revised_assumptions))))
    second = submission(iteration=2, parent_cycle_sha256=cycle,
        prior_revision_sha256=digest(("H1", first.revised_statement, first.revised_scope, first.revised_assumptions)),
        challenge_outcome="COUNTEREXAMPLE_FOUND", counterexample_refs=("ce-1",),
        human_decision="CONTINUE", human_rationale="Continue without changing revision.")
    p = build_rechallenge_convergence_portfolio(refinement(), (first, second))
    assert p.assessments[-1].status == "NON_PROGRESS"


def test_digest_tampering_detected():
    p = build_rechallenge_convergence_portfolio(refinement(), (submission(),))
    with pytest.raises(ValueError):
        validate_rechallenge_convergence_portfolio(replace(p, portfolio_sha256="f"*64))


def test_proof_state_cannot_be_promoted():
    p = build_rechallenge_convergence_portfolio(refinement(), (submission(),))
    with pytest.raises(ValueError):
        validate_rechallenge_convergence_portfolio(replace(p, proof_validity="VERIFIED"))
