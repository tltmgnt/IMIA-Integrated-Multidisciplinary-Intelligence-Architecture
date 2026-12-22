import copy
import pytest

from imia.experiment_execution import execute_experiment_plan, verify_execution_package


def sample_plan():
    return {
        "gap_id": "NODE-1",
        "hypotheses": [{"id": "H-NODE-1-PRESENT"}, {"id": "H-NODE-1-ABSENT"}],
        "experiment_design": {
            "status": "READY_FOR_EXPERT_REVIEW",
            "preregistered": True,
            "execution_status": "NOT_EXECUTED",
        },
    }


def sample_problem():
    return {
        "problem_id": "exp-14",
        "title": "Bounded linear optimization",
        "variables": {"x": {"min": 0, "max": 5}, "y": {"min": 0, "max": 4}},
        "objective": {"sense": "max", "coefficients": {"x": 3, "y": 2}},
        "constraints": [{"name": "capacity", "coefficients": {"x": 1, "y": 1},
                         "sense": "<=", "rhs": 5}],
    }


def test_executes_and_replays_bounded_experiment():
    result = execute_experiment_plan(sample_plan(), sample_problem())
    assert result["execution_status"] == "EXECUTED"
    assert result["replay"]["valid"] is True
    assert result["replay"]["reproduced"] is True
    assert result["prediction_comparison"]["status"] == "NOT_COMPARED"
    assert verify_execution_package(result)["valid"] is True


def test_preregistered_expectation_is_compared_field_by_field():
    result = execute_experiment_plan(sample_plan(), sample_problem(),
        preregistered_expectation={"candidate_status": "CANDIDATE",
                                   "objective_value": 15, "assignment": {"x": 5, "y": 0}})
    assert result["prediction_comparison"]["status"] == "PREDICTION_MATCH"
    mismatch = execute_experiment_plan(sample_plan(), sample_problem(),
        preregistered_expectation={"objective_value": 999})
    assert mismatch["prediction_comparison"]["status"] == "PREDICTION_MISMATCH"
    assert mismatch["prediction_comparison"]["mismatched_fields"] == ["objective_value"]


def test_incomplete_or_unpreregistered_plan_is_not_executed():
    plan = sample_plan()
    plan["experiment_design"]["status"] = "INCOMPLETE_PROTOCOL"
    with pytest.raises(ValueError):
        execute_experiment_plan(plan, sample_problem())
    plan = sample_plan()
    plan["experiment_design"]["preregistered"] = False
    with pytest.raises(ValueError):
        execute_experiment_plan(plan, sample_problem())


def test_invalid_expectations_and_budgets_fail_closed():
    with pytest.raises(ValueError):
        execute_experiment_plan(sample_plan(), sample_problem(),
                                preregistered_expectation={"invented_metric": 2})
    with pytest.raises(ValueError):
        execute_experiment_plan(sample_plan(), sample_problem(), max_states=0)


def test_tampered_execution_package_is_detected():
    result = execute_experiment_plan(sample_plan(), sample_problem())
    altered = copy.deepcopy(result)
    altered["observed"]["objective_value"] = -1
    check = verify_execution_package(altered)
    assert check["valid"] is False
    assert "execution package digest mismatch" in check["errors"]


def test_computational_success_does_not_claim_scientific_acceptance():
    result = execute_experiment_plan(sample_plan(), sample_problem(),
        preregistered_expectation={"candidate_status": "CANDIDATE"})
    assert result["governance"]["scientific_acceptance"] == "NOT_EVALUATED"
    assert result["governance"]["claim_supported"] is False
    assert result["evidence_candidate"]["traceable"] is False
