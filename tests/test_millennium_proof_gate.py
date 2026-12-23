import pytest

from imia.millennium_proof_gate import (
    CAMPAIGN_BASELINES, campaign_baseline, evaluate_proof_completion,
)

def records():
    statement = {
        "statement_text": "Exact theorem statement",
        "statement_sha256": "a" * 64,
        "source_url": "https://www.claymath.org/millennium-problems/",
        "quantifiers_explicit": True, "assumptions_explicit": True,
        "expert_statement_fidelity_review": True,
    }
    gap = {"known_results_review_ref": "lit:1", "unproved_gap": "gap",
           "dependency_map_ref": "deps:1", "literature_review_complete": True}
    contribution = {"contribution_type": "THEOREM", "statement": "Theorem T",
                    "artifact_ref": "theorem:1", "novelty_review_ref": "novelty:1"}
    proof = {"proof_artifact_ref": "proof:1", "proof_digest": "b" * 64,
             "dependency_manifest_ref": "manifest:1", "all_lemmas_included": True,
             "all_assumptions_declared": True, "complete_argument_review_ref": "review:proof"}
    formal = {"proof_assistant": "Lean", "version": "4.x", "run_ref": "lean:1",
              "verified_statement_digest": "a" * 64, "result": "PASSED",
              "unacknowledged_axioms": [], "axiom_audit_ref": "axioms:1",
              "statement_correspondence_review_ref": "correspondence:1",
              "proof_digest": "b" * 64, "runner_id": "runner-A",
              "environment_id": "env-A"}
    reproduction = {"reproduction_report_ref": "repro:1", "runner_id": "runner-B",
                    "environment_id": "env-B", "proof_digest": "b" * 64,
                    "result": "REPRODUCED", "independent_of_formal_run": True}
    expert = {"review_report_ref": "expert:1", "reviewer_identity": "reviewer-1",
              "review_date": "2026-12-22", "rationale": "Reviewed",
              "result": "APPROVED", "conflict_of_interest_disclosed": True,
              "statement_and_proof_reviewed": True, "reviewer_independent": True}
    return dict(problem_id="riemann-hypothesis", exact_statement=statement,
                research_gap=gap, mathematical_contribution=contribution,
                proof=proof, formal_verification=formal,
                independent_reproduction=reproduction, expert_review=expert)

def assess(**overrides):
    data = records()
    data.update(overrides)
    return evaluate_proof_completion(**data)

def test_six_campaign_baselines_are_explicitly_not_verified():
    assert len(CAMPAIGN_BASELINES) == 6
    for problem_id in CAMPAIGN_BASELINES:
        result = campaign_baseline(problem_id)
        assert result["campaign_status"] == "NOT_VERIFIED"
        assert result["solution_claim"] is False
        assert result["evidence_class"] == "BOUNDED_COMPUTATIONAL_BASELINE"

def test_baseline_explains_scope_mismatch_for_each_problem():
    assert "25,000" in campaign_baseline("riemann-hypothesis")["tested"]
    assert "16 assignments" in campaign_baseline("p-vs-np")["tested"]
    assert "heat-equation" in campaign_baseline("navier-stokes")["tested"]
    assert "U(1)" in campaign_baseline("yang-mills-mass-gap")["tested"]
    assert "point counts" in campaign_baseline("birch-swinnerton-dyer")["tested"]
    assert "matrix-rank" in campaign_baseline("hodge-conjecture")["tested"]

def test_missing_evidence_cannot_be_called_solved():
    result = assess(proof={})
    assert result["status"] == "NOT_VERIFIED"
    assert result["solution_claim"] is False
    assert "complete_proof_derivation" in result["blockers"]

def test_all_declared_gates_produce_candidate_completion_not_prize_acceptance():
    result = assess()
    assert result["status"] == "SOLVED"
    assert result["passed_gate_count"] == 7
    assert result["trust_boundary"]["clay_prize_acceptance_determined"] is False

def test_unacknowledged_axioms_block_formal_verification():
    formal = records()["formal_verification"]
    formal["unacknowledged_axioms"] = ["sorryAx"]
    result = assess(formal_verification=formal)
    assert result["status"] == "NOT_VERIFIED"
    assert "formal_verification" in result["blockers"]

def test_formalized_statement_must_match_proof_assistant_digest():
    formal = records()["formal_verification"]
    formal["verified_statement_digest"] = "c" * 64
    result = assess(formal_verification=formal)
    assert "formal_verification" in result["blockers"]

def test_reproduction_must_be_independent_and_digest_matched():
    reproduction = records()["independent_reproduction"]
    reproduction["runner_id"] = "runner-A"
    result = assess(independent_reproduction=reproduction)
    assert "independent_reproduction" in result["blockers"]

def test_expert_review_is_required_and_must_be_independent():
    expert = records()["expert_review"]
    expert["reviewer_independent"] = False
    result = assess(expert_review=expert)
    assert "independent_expert_review" in result["blockers"]

def test_counterexample_is_an_allowed_contribution_type():
    contribution = records()["mathematical_contribution"]
    contribution["contribution_type"] = "COUNTEREXAMPLE"
    assert assess(mathematical_contribution=contribution)["status"] == "SOLVED"

def test_unknown_problem_is_rejected():
    with pytest.raises(KeyError, match="unknown Millennium"):
        campaign_baseline("not-a-millennium-problem")

def test_assessment_digest_is_deterministic():
    assert assess() == assess()
