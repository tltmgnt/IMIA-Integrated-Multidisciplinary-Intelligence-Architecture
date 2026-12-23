import pytest

from imia.mathematical_falsification import (
    register_falsification_campaign, run_falsification_campaign,
)
from imia.proof_registry import Claim, ProofRegistry


def counterexample_spec():
    return {
        "claim_id": "C-1",
        "variables": {"x": {"min": 0, "max": 5}},
        "assumptions": [{"coefficients": {"x": 1}, "sense": ">=", "rhs": 0}],
        "claim": {"coefficients": {"x": 1}, "sense": ">=", "rhs": 2},
    }


def true_on_domain_spec():
    spec = counterexample_spec()
    spec["claim"] = {"coefficients": {"x": 1}, "sense": ">=", "rhs": 0}
    return spec


def test_campaign_finds_and_rechecks_concrete_witness():
    result = run_falsification_campaign([
        {"case_id": "case-1", "specification": counterexample_spec()}
    ])
    assert result["status"] == "COUNTEREXAMPLE_FOUND"
    assert result["cases"][0]["witness_independently_rechecked"] is True
    assert result["cases"][0]["result"]["counterexample"]["assignment"] == {"x": 0}


def test_bounded_no_counterexample_not_a_proof():
    result = run_falsification_campaign([
        {"case_id": "case-1", "specification": true_on_domain_spec()}
    ])
    assert result["status"] == "NO_COUNTEREXAMPLE_WITHIN_BOUNDS"
    assert result["governance"]["no_counterexample_means_theorem_proved"] is False


def test_budget_exhaustion_remains_incomplete():
    spec = counterexample_spec()
    spec["variables"]["x"]["max"] = 500
    result = run_falsification_campaign([
        {"case_id": "case-1", "specification": spec, "max_states": 2}
    ])
    assert result["status"] == "SEARCH_INCOMPLETE"
    assert result["cases"][0]["witness_independently_rechecked"] is True
    assert result["cases"][0]["result"]["counterexample"] is not None


def test_invalid_spec_is_preserved_not_silently_dropped():
    result = run_falsification_campaign([
        {"case_id": "bad", "specification": {"claim_id": "bad"}}
    ])
    assert result["status"] == "SEARCH_INVALID"
    assert result["case_count"] == 1


def test_duplicate_case_ids_rejected():
    with pytest.raises(ValueError):
        run_falsification_campaign([
            {"case_id": "same", "specification": counterexample_spec()},
            {"case_id": "same", "specification": counterexample_spec()},
        ])


def test_campaign_rejects_invalid_budget():
    with pytest.raises(ValueError):
        run_falsification_campaign(
            [{"case_id": "case-1", "specification": counterexample_spec()}],
            default_max_states=0,
        )


def test_registry_persistence_and_no_claim_promotion():
    campaign = run_falsification_campaign([
        {"case_id": "case-1", "specification": counterexample_spec()}
    ])
    registry = ProofRegistry(claims=[Claim(id="C-1", statement="forall x, x >= 0")])
    updated = register_falsification_campaign(registry, campaign=campaign)
    restored = ProofRegistry.from_dict(updated.to_dict())
    assert len(restored.counterexample_searches) == 1
    assert restored.claims[0].status == "PROPOSED"


def test_duplicate_registration_rejected():
    campaign = run_falsification_campaign([
        {"case_id": "case-1", "specification": counterexample_spec()}
    ])
    registry = register_falsification_campaign(
        ProofRegistry(claims=[Claim(id="C-1", statement="forall x, x >= 0")]),
        campaign=campaign)
    with pytest.raises(ValueError):
        register_falsification_campaign(registry, campaign=campaign)


def test_unknown_claim_link_rejected():
    campaign = run_falsification_campaign([
        {"case_id": "case-1", "specification": counterexample_spec()}
    ])
    with pytest.raises(ValueError):
        register_falsification_campaign(ProofRegistry(), campaign=campaign)


def test_multiple_claims_keep_separate_outcomes():
    result = run_falsification_campaign([
        {"case_id": "refuted", "specification": counterexample_spec()},
        {"case_id": "survives", "specification": true_on_domain_spec()},
    ])
    assert result["counts"]["COUNTEREXAMPLE_FOUND"] == 1
    assert result["counts"]["NO_COUNTEREXAMPLE_WITHIN_BOUNDS"] == 1


def test_campaign_tampering_rejected_before_registration():
    campaign = run_falsification_campaign([
        {"case_id": "case-1", "specification": counterexample_spec()}
    ])
    campaign["status"] = "NO_COUNTEREXAMPLE_WITHIN_BOUNDS"
    with pytest.raises(ValueError, match="campaign digest mismatch"):
        register_falsification_campaign(ProofRegistry(), campaign=campaign)
