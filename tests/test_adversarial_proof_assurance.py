from imia.adversarial_proof_assurance import (
    assess_adversarial_challenge, create_adversarial_challenge_plan,
    register_adversarial_challenge,
)
from imia.proof_registry import Claim, ProofRegistry


def plan():
    return create_adversarial_challenge_plan(source_sha256="a" * 64)


def executed(plan, outcome="CHALLENGE_SURVIVED"):
    return {
        "executed": True,
        "execution_environment": "ci-runner-01",
        "toolchain_fingerprint": "lean4:4.x",
        "dependency_fingerprint": "mathlib:locked",
        "case_results": [
            {"case_id": case["case_id"], "execution_environment": "ci-runner-01",
             "mutation_sha256": "b" * 64, "outcome": outcome}
            for case in plan["cases"]
        ],
    }


def test_plan_is_deterministic_and_not_executed():
    assert plan() == plan()
    assert plan()["execution_performed"] is False


def test_not_run_is_not_survival():
    assert assess_adversarial_challenge(plan(), {"executed": False})["status"] == "CHALLENGE_NOT_RUN"


def test_complete_bounded_survival():
    p = plan()
    assert assess_adversarial_challenge(p, executed(p))["status"] == "CHALLENGE_SURVIVED_BOUNDED_TESTS"


def test_counterexample_is_reported():
    p = plan()
    assert assess_adversarial_challenge(p, executed(p, "COUNTEREXAMPLE_FOUND"))["status"] == "CHALLENGE_COUNTEREXAMPLE_FOUND"


def test_proof_invalidation_is_reported():
    p = plan()
    assert assess_adversarial_challenge(p, executed(p, "PROOF_INVALIDATED"))["status"] == "CHALLENGE_PROOF_INVALIDATED"


def test_missing_case_is_incomplete():
    p = plan()
    e = executed(p)
    e["case_results"].pop()
    assert assess_adversarial_challenge(p, e)["status"] == "CHALLENGE_INCOMPLETE"


def test_tampered_plan_rejected():
    import pytest
    p = plan()
    p["cases"][0]["kind"] = "ALTERED"
    with pytest.raises(ValueError):
        assess_adversarial_challenge(p, executed(p))


def test_registry_round_trip_and_no_claim_promotion():
    p = plan()
    result = assess_adversarial_challenge(p, executed(p))
    registry = ProofRegistry(claims=[Claim(id="C1", statement="Claim")])
    updated = register_adversarial_challenge(registry, evidence_id="ADV-E1", challenge_result=result)
    restored = ProofRegistry.from_dict(updated.to_dict())
    assert restored.adversarial_challenges[0].status == "CHALLENGE_SURVIVED_BOUNDED_TESTS"
    assert restored.claims[0].status == "PROPOSED"


def test_duplicate_evidence_id_rejected():
    import pytest
    p = plan()
    result = assess_adversarial_challenge(p, executed(p))
    registry = register_adversarial_challenge(
        ProofRegistry(), evidence_id="ADV-E1", challenge_result=result)
    with pytest.raises(ValueError):
        register_adversarial_challenge(registry, evidence_id="ADV-E1", challenge_result=result)


def test_invalid_execution_evidence_is_incomplete():
    p = plan()
    e = executed(p)
    e["case_results"][0]["mutation_sha256"] = ""
    assert assess_adversarial_challenge(p, e)["status"] == "CHALLENGE_INCOMPLETE"
