from imia.mathematical_assurance import assess_mathematical_claim

D = "a" * 64


def dossier(kind="COMPUTATIONAL_OBSERVATION"):
    evidence = {
        "protocol_sha256": D, "input_sha256": D, "output_sha256": D,
        "execution_reproducible": True,
    }
    if kind == "EMPIRICAL_RESULT":
        evidence = {"estimand": "ATE", "design": "randomized", "uncertainty": "95% interval",
                    "controls": "negative control", "sensitivity_analysis": "bounded",
                    "independent_reproduction_status": "PLAN_RECORDED"}
    elif kind == "SYMBOLIC_IDENTITY":
        evidence = {"exact_expression": "f(x)=g(x)", "domain_checks": ["x in R"],
                    "singularity_checks": "denominators nonzero", "independent_cas_or_hand_derivation": "hand derivation"}
    elif kind == "FORMAL_THEOREM":
        evidence = {"proof_artifact_sha256": D}
    elif kind == "CONJECTURE":
        evidence = {"supporting_evidence": "finite computational evidence", "disposition": "CONJECTURE"}
    return {
        "schema": "imia.mathematical-claim/1.0", "claim_id": "claim-001",
        "claim_type": kind, "statement": "For all x in the declared domain, f(x) = g(x).",
        "domain": "x in {0, 1, 2}", "assumptions": ["The input domain is exactly the declared finite set."],
        "derivation": {"method": "independent hand derivation", "artifact_sha256": D},
        "proof_obligations": [{"id": "PO-1", "description": "Check all domain elements", "status": "DISCHARGED"}],
        "counterexample_search": {"method": "exhaustive enumeration", "scope": "all three domain elements", "status": "NO_COUNTEREXAMPLE_FOUND_WITHIN_SCOPE"},
        "independent_check": {"method": "separate reference implementation", "status": "PASSED", "artifact_sha256": D},
        "validation": {"software_tests": "PASSED", "mathematical_review": "PASSED", "formal_proof": "NOT_APPLICABLE"},
        "provenance": [{"kind": "input", "reference": "fixture://finite-domain", "sha256": D}],
        "limitations": ["Only the finite declared domain is covered."],
        "class_evidence": evidence,
    }


def test_complete_claim_is_only_eligible_for_review():
    result = assess_mathematical_claim(dossier())
    assert result["eligible_for_review"] is True
    assert result["scientific_truth_asserted"] is False
    assert result["theorem_certified"] is False
    assert result["epistemic_state_mutated"] is False


def test_open_obligation_blocks():
    item = dossier()
    item["proof_obligations"][0]["status"] = "OPEN"
    assert not assess_mathematical_claim(item)["eligible_for_review"]


def test_counterexample_blocks():
    item = dossier()
    item["counterexample_search"]["status"] = "COUNTEREXAMPLE_FOUND"
    assert not assess_mathematical_claim(item)["eligible_for_review"]


def test_formal_theorem_requires_kernel_verified_proof_metadata():
    item = dossier("FORMAL_THEOREM")
    assert not assess_mathematical_claim(item)["eligible_for_review"]
    item["validation"].update({"formal_proof": "KERNEL_VERIFIED", "prover": "Lean",
                               "prover_version": "4.x", "trusted_kernel": "Lean kernel"})
    assert assess_mathematical_claim(item)["eligible_for_review"]


def test_empirical_claim_requires_design_uncertainty_and_sensitivity():
    item = dossier("EMPIRICAL_RESULT")
    assert assess_mathematical_claim(item)["eligible_for_review"]
    del item["class_evidence"]["uncertainty"]
    assert "EMPIRICAL_EVIDENCE_MISSING_UNCERTAINTY" in assess_mathematical_claim(item)["blockers"]


def test_conjecture_is_never_promoted_to_theorem():
    item = dossier("CONJECTURE")
    result = assess_mathematical_claim(item)
    assert result["eligible_for_review"]
    assert result["theorem_certified"] is False


def test_not_applicable_obligation_requires_rationale():
    item = dossier()
    item["proof_obligations"][0]["status"] = "NOT_APPLICABLE"
    assert not assess_mathematical_claim(item)["eligible_for_review"]
    item["proof_obligations"][0]["rationale"] = "No proof obligation applies to this descriptive check."
    assert assess_mathematical_claim(item)["eligible_for_review"]


def test_missing_independent_artifact_blocks():
    item = dossier()
    item["independent_check"].pop("artifact_sha256")
    assert not assess_mathematical_claim(item)["eligible_for_review"]


def test_malformed_search_fails_closed_without_crashing():
    item = dossier()
    item["counterexample_search"] = None
    assert not assess_mathematical_claim(item)["eligible_for_review"]
