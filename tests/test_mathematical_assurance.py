from imia.mathematical_assurance import assess_mathematical_claim

D = "a" * 64


def valid_claim(kind="COMPUTATIONAL_OBSERVATION"):
    return {
        "schema": "imia.mathematical-claim/1.0",
        "claim_id": "claim-001",
        "claim_type": kind,
        "statement": "For all x in the declared finite domain, f(x) = g(x).",
        "domain": "x in {0, 1, 2}",
        "assumptions": ["The input domain is exactly the declared finite set."],
        "derivation": {"method": "independent hand derivation", "artifact_sha256": D},
        "proof_obligations": [{"id": "PO-1", "description": "Check all domain elements", "status": "DISCHARGED"}],
        "counterexample_search": {"method": "exhaustive enumeration", "scope": "all three domain elements", "status": "NO_COUNTEREXAMPLE_FOUND_WITHIN_SCOPE"},
        "independent_check": {"method": "separate reference implementation", "status": "PASSED", "artifact_sha256": D},
        "validation": {"software_tests": "PASSED", "mathematical_review": "PASSED", "formal_proof": "NOT_APPLICABLE"},
        "provenance": [{"kind": "input", "reference": "fixture://finite-domain", "sha256": D}],
        "limitations": ["Only the finite declared domain is covered."],
    }


def test_complete_claim_is_only_eligible_for_review():
    result = assess_mathematical_claim(valid_claim())
    assert result["eligible_for_review"] is True
    assert result["scientific_truth_asserted"] is False
    assert result["theorem_certified"] is False
    assert result["epistemic_state_mutated"] is False


def test_open_obligation_blocks():
    claim = valid_claim()
    claim["proof_obligations"][0]["status"] = "OPEN"
    result = assess_mathematical_claim(claim)
    assert not result["eligible_for_review"]
    assert "UNRESOLVED_PROOF_OBLIGATION:PO-1" in result["blockers"]


def test_counterexample_blocks():
    claim = valid_claim()
    claim["counterexample_search"]["status"] = "COUNTEREXAMPLE_FOUND"
    result = assess_mathematical_claim(claim)
    assert not result["eligible_for_review"]


def test_theorem_requires_kernel_verified_proof_and_toolchain():
    claim = valid_claim("FORMAL_THEOREM")
    result = assess_mathematical_claim(claim)
    assert not result["eligible_for_review"]
    assert "FORMAL_PROOF_NOT_KERNEL_VERIFIED" in result["blockers"]
    claim["validation"].update({
        "formal_proof": "KERNEL_VERIFIED", "prover": "Lean",
        "prover_version": "4.x", "trusted_kernel": "Lean kernel"
    })
    assert assess_mathematical_claim(claim)["eligible_for_review"]


def test_missing_independent_check_blocks():
    claim = valid_claim()
    claim["independent_check"]["status"] = "NOT_PERFORMED"
    assert not assess_mathematical_claim(claim)["eligible_for_review"]


def test_duplicate_obligation_ids_block():
    claim = valid_claim()
    claim["proof_obligations"].append(claim["proof_obligations"][0].copy())
    assert "DUPLICATE_PROOF_OBLIGATION_ID" in assess_mathematical_claim(claim)["blockers"]
