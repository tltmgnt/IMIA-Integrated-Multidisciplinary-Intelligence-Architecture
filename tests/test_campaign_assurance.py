from imia.campaign_assurance import (
    canonical_digest,
    evaluate_campaign,
    validate_preregistration,
)

def prereg():
    return {
        "problem_id": "riemann-hypothesis",
        "target_statement": "All nontrivial zeros have real part one half.",
        "statement_source": "https://www.claymath.org/millennium/riemann-hypothesis/",
        "statement_checked_at": "2026-12-22",
        "assumptions": ["official formulation to be source-checked"],
        "hypotheses": ["candidate analytic estimate"],
        "methods": ["symbolic and interval arithmetic"],
        "search_bounds": {"height": 100},
        "falsification_tests": ["test known zero tables and interval edge cases"],
        "known_limitations": ["finite height cannot establish the global statement"],
    }

def execution():
    output = {"sample": [1, 2, 3], "result": "bounded"}
    return {
        "run_id": "run-001", "started_at": "2026-12-22T00:00:00Z",
        "completed_at": "2026-12-22T00:01:00Z", "method": "exact finite check",
        "configuration": {"bound": 3}, "output": output,
        "output_digest": canonical_digest(output),
        "implementation_id": "implementation-A", "operator": "agent-A",
    }

def reproduction():
    return {
        "reproduction_id": "rep-001", "reviewer_or_agent": "reviewer-B",
        "implementation_id": "implementation-B", "executed_at": "2026-12-22T01:00:00Z",
        "output_digest": execution()["output_digest"], "method_difference": "separate implementation",
    }

def fidelity():
    return {
        "target_object_mapping": "finite test object maps to declared restricted subcase only",
        "assumption_alignment": "assumptions listed and bounded",
        "invariant_preservation": "exact arithmetic invariants checked",
        "error_or_convergence_argument": "not applicable to exact finite enumeration",
        "assessment_status": "EXACT_TARGET_OBJECT",
    }

def complete_bundle():
    return {
        "preregistration": prereg(), "execution": execution(),
        "reproduction": reproduction(), "fidelity": fidelity(),
        "human_review": {"reviewer": "mathematical-reviewer", "decision": "ACCEPT_RECORD"},
    }

def test_valid_preregistration_has_no_missing_fields():
    assert validate_preregistration(prereg()) == []

def test_unknown_campaign_is_rejected():
    record = prereg()
    record["problem_id"] = "unknown"
    assert any("problem_id" in e for e in validate_preregistration(record))

def test_valid_complete_bundle_does_not_promote_claim():
    result = evaluate_campaign(complete_bundle())
    assert result["assurance_state"] == "REPRODUCED_REVIEWED_RECORD"
    assert result["claim_state_changed"] is False
    assert result["solution_claim"] is False
    assert result["theorem_resolution"] == "NOT_ASSESSED"

def test_output_digest_mismatch_blocks_campaign():
    bundle = complete_bundle()
    bundle["execution"]["output_digest"] = "0" * 64
    result = evaluate_campaign(bundle)
    assert any("output_digest" in e for e in result["errors"])

def test_same_implementation_blocks_independence():
    bundle = complete_bundle()
    bundle["reproduction"]["implementation_id"] = bundle["execution"]["implementation_id"]
    result = evaluate_campaign(bundle)
    assert any("implementation must differ" in e for e in result["errors"])

def test_same_operator_blocks_independence():
    bundle = complete_bundle()
    bundle["reproduction"]["reviewer_or_agent"] = bundle["execution"]["operator"]
    result = evaluate_campaign(bundle)
    assert any("operator must differ" in e for e in result["errors"])

def test_missing_fidelity_blocks_campaign():
    bundle = complete_bundle()
    bundle["fidelity"] = {"assessment_status": "NO_FIDELITY_ARGUMENT"}
    result = evaluate_campaign(bundle)
    assert any("fidelity" in e for e in result["errors"])

def test_surrogate_record_never_becomes_target_evidence():
    bundle = complete_bundle()
    bundle["fidelity"]["assessment_status"] = "ARGUED_SURROGATE"
    bundle["fidelity"]["human_reviewer"] = "reviewer-C"
    result = evaluate_campaign(bundle)
    assert result["assurance_state"] == "REPRODUCED_SURROGATE_REVIEWED_NOT_TARGET_EVIDENCE"
    assert result["solution_claim"] is False

def test_human_review_required():
    bundle = complete_bundle()
    bundle["human_review"] = None
    result = evaluate_campaign(bundle)
    assert any("human review" in e for e in result["errors"])

def test_formal_compile_is_not_semantic_acceptance():
    bundle = complete_bundle()
    bundle["formal_proof"] = {
        "compiler_result": "SUCCESS", "artifact_digest": "abc123",
        "statement_fidelity_review": True,
    }
    result = evaluate_campaign(bundle)
    assert result["proof_artifact_state"] == "COMPILED_REQUIRES_SEMANTIC_REVIEW"
    assert result["claim_state_changed"] is False
