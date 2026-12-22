import copy

from imia.experiment_execution import execute_experiment_plan
from imia.cross_problem_discovery import analyze_cross_problem_packages


def plan(gap):
    return {"gap_id": gap, "hypotheses": [],
            "experiment_design": {"status": "READY_FOR_EXPERT_REVIEW",
                                  "preregistered": True, "execution_status": "NOT_EXECUTED"}}


def problem(problem_id="p1", coefficient=3):
    return {
        "problem_id": problem_id, "title": "Bounded integer test",
        "variables": {"x": {"min": 0, "max": 3}, "y": {"min": 0, "max": 2}},
        "objective": {"sense": "max", "coefficients": {"x": coefficient, "y": 2}},
        "constraints": [{"name": "capacity", "coefficients": {"x": 1, "y": 1},
                         "sense": "<=", "rhs": 3}],
    }


def package(problem_data, gap):
    return execute_experiment_plan(
        plan(gap), problem_data,
        preregistered_expectation={"candidate_status": "CANDIDATE"},
    )


def test_identical_encoded_structures_are_grouped_and_proposed_not_accepted():
    a = package(problem("alpha"), "G-A")
    b = package(problem("beta"), "G-B")
    result = analyze_cross_problem_packages([a, b])
    assert result["summary"]["validated"] == 2
    assert result["summary"]["recurring_exact_structures"] == 1
    assert result["pairwise_relationships"][0]["relationship"] == "EXACT_STRUCTURE"
    assert result["hypotheses"][0]["status"] == "PROPOSED"
    assert result["governance"]["scientific_acceptance"] == "NOT_EVALUATED"


def test_similar_but_nonidentical_problems_are_not_called_equivalent():
    a = package(problem("alpha", coefficient=3), "G-A")
    b = package(problem("beta", coefficient=4), "G-B")
    result = analyze_cross_problem_packages([a, b])
    assert result["summary"]["validated"] == 2
    assert result["pairwise_relationships"][0]["identical_encoded_structure"] is False
    assert result["pairwise_relationships"][0]["relationship"] != "EXACT_STRUCTURE"


def test_tampered_package_is_rejected_before_comparison():
    a = package(problem("alpha"), "G-A")
    b = package(problem("beta"), "G-B")
    tampered = copy.deepcopy(b)
    tampered["observed"]["objective_value"] = -999
    result = analyze_cross_problem_packages([a, tampered])
    assert result["summary"]["validated"] == 1
    assert result["summary"]["rejected"] == 1
    assert result["pairwise_relationships"] == []


def test_duplicate_package_is_rejected():
    a = package(problem("alpha"), "G-A")
    result = analyze_cross_problem_packages([a, a])
    assert result["summary"]["validated"] == 1
    assert result["rejected_packages"][0]["reason"] == "duplicate execution package"


def test_empty_input_is_a_valid_empty_analysis():
    result = analyze_cross_problem_packages([])
    assert result["summary"]["validated"] == 0
    assert result["hypotheses"] == []
    assert result["governance"]["causal_claims_made"] is False
