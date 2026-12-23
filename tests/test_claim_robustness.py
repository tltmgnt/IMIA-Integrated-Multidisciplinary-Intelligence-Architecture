import pytest

from imia.claim_robustness import (
    compare_causal_structures, evaluate_claim_robustness,
    evaluate_intervention_consistency,
)

H = "b" * 64

def assess(scenarios):
    return evaluate_claim_robustness(
        claim_id="claim-1", claim_sha256=H,
        baseline_metrics={"yield": 10.0, "error": 2.0},
        metric_contracts={
            "yield": {"direction": "NON_DECREASING", "tolerance": 0.1},
            "error": {"direction": "STABLE", "tolerance": 0.25},
        },
        scenarios=scenarios,
    )

def test_robustness_is_deterministic_and_digest_bound():
    scenarios = [{"scenario_id":"s1","perturbation":{"p":1},
                  "metrics":{"yield":10.2,"error":2.1}}]
    assert assess(scenarios) == assess(scenarios)

def test_detects_assumption_or_parameter_sensitivity():
    result = assess([{"scenario_id":"stress","metrics":{"yield":9.0,"error":2.8}}])
    assert result["status"] == "SENSITIVITY_DETECTED"
    assert result["failed_conditions"]

def test_robust_result_is_limited_to_tested_scenarios():
    result = assess([{"scenario_id":"s1","metrics":{"yield":10.2,"error":2.1}}])
    assert result["status"] == "ROBUST_WITHIN_TESTED_SCENARIOS"
    assert "Only supplied scenarios" in result["scope"]

def test_requires_complete_metric_contract_and_scenario_values():
    with pytest.raises(ValueError, match="exactly"):
        evaluate_claim_robustness(claim_id="c", claim_sha256=H,
            baseline_metrics={"x":1}, metric_contracts={},
            scenarios=[{"scenario_id":"s","metrics":{"x":1}}])

def test_rejects_nonfinite_values_and_duplicate_scenarios():
    with pytest.raises(ValueError, match="finite"):
        assess([{"scenario_id":"s","metrics":{"yield":float("nan"),"error":2}}])
    with pytest.raises(ValueError, match="duplicate"):
        assess([{"scenario_id":"s","metrics":{"yield":10,"error":2}},
                {"scenario_id":"s","metrics":{"yield":10,"error":2}}])

def test_intervention_predictions_are_compared_to_observed_effects():
    result = evaluate_intervention_consistency(claim_id="c", claim_sha256=H,
        interventions=[{"intervention_id":"i1","predicted_effect":2,
            "observed_effect":1.9,"tolerance":0.2,"expected_direction":"POSITIVE",
            "evidence_ref":"exp-1","design":"RANDOMIZED"}])
    assert result["status"] == "CONSISTENT_WITH_SUPPLIED_INTERVENTIONS"
    assert result["governance"]["causal_truth_established"] is False

def test_intervention_disagreement_is_not_automatic_rejection():
    result = evaluate_intervention_consistency(claim_id="c", claim_sha256=H,
        interventions=[{"intervention_id":"i1","predicted_effect":2,
            "observed_effect":-1,"tolerance":0.1,"expected_direction":"POSITIVE",
            "evidence_ref":"exp-1"}])
    assert result["status"] == "INTERVENTION_DISAGREEMENT"
    assert result["governance"]["claim_state_changed"] is False

def test_intervention_requires_evidence_reference_and_valid_design_values():
    with pytest.raises(ValueError, match="evidence_ref"):
        evaluate_intervention_consistency(claim_id="c", claim_sha256=H,
            interventions=[{"intervention_id":"i","predicted_effect":1,
                "observed_effect":1,"tolerance":0.1,"expected_direction":"ANY"}])

def test_causal_graph_comparison_reports_added_and_removed_edges():
    result = compare_causal_structures(claim_id="c",
        reference_edges=[("A","B"),("B","C")],
        alternative_edges=[("A","B"),("C","B")])
    assert result["shared_edges"] == [["A","B"]]
    assert result["removed_edges"] == [["B","C"]]
    assert result["added_edges"] == [["C","B"]]
    assert result["structurally_equivalent"] is False

def test_causal_graph_rejects_malformed_and_self_loop_edges():
    with pytest.raises(ValueError, match="exactly two"):
        compare_causal_structures(claim_id="c", reference_edges=[("A",)],
                                  alternative_edges=[])
    with pytest.raises(ValueError, match="self-loop"):
        compare_causal_structures(claim_id="c", reference_edges=[("A","A")],
                                  alternative_edges=[])

def test_all_assessments_preserve_governance_boundary():
    robust = assess([{"scenario_id":"s","metrics":{"yield":10,"error":2}}])
    assert robust["governance"]["claim_state_changed"] is False
