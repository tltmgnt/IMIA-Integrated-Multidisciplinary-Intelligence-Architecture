from copy import deepcopy

import pytest

from imia.polynomial import (
    PolynomialProblemError,
    evaluate_polynomial,
    search_polynomial_conjecture,
    solve_polynomial_problem,
    validate_polynomial_problem,
)


def _problem():
    return {
        "problem_id": "quadratic-demo",
        "title": "Bounded nonlinear integer optimization",
        "variables": {"x": {"min": -3, "max": 3}, "y": {"min": 0, "max": 2}},
        "objective": {"sense": "min", "terms": [
            {"coefficient": 1, "powers": {"x": 2}},
            {"coefficient": 1, "powers": {"y": 2}},
            {"coefficient": -2, "powers": {"x": 1}},
        ]},
        "constraints": [
            {"name": "nonlinear", "terms": [
                {"coefficient": 1, "powers": {"x": 2}},
                {"coefficient": 1, "powers": {"y": 2}},
            ], "sense": ">=", "rhs": 1}
        ],
    }


def test_exact_polynomial_evaluation():
    assert evaluate_polynomial([
        {"coefficient": 3, "powers": {"x": 2, "y": 1}},
        {"coefficient": -2, "powers": {}},
    ], {"x": 2, "y": 3}) == 34


def test_bounded_nonlinear_optimum_and_independent_recheck():
    result = solve_polynomial_problem(_problem())
    assert result["candidate"]["assignment"] == {"x": 1, "y": 0}
    assert result["candidate"]["objective_value"] == -1
    assert result["verification"]["status"] == "PASS"
    assert result["verification"]["independent_reenumeration"] is True
    assert result["disposition"] == "VERIFIED_FINITE_DOMAIN_OPTIMUM_REQUIRES_HUMAN_REVIEW"


def test_nonlinear_equation_feasibility_exact():
    problem = _problem()
    problem["objective"] = {"sense": "min", "terms": [
        {"coefficient": 1, "powers": {"x": 2}}
    ]}
    problem["constraints"] = [{
        "name": "circle", "terms": [
            {"coefficient": 1, "powers": {"x": 2}},
            {"coefficient": 1, "powers": {"y": 2}},
        ], "sense": "==", "rhs": 1
    }]
    result = solve_polynomial_problem(problem)
    assert result["candidate"]["assignment"] in (
        {"x": -1, "y": 0}, {"x": 0, "y": 1}, {"x": 0, "y": -1}, {"x": 1, "y": 0}
    )


def test_infeasible_polynomial_system_is_explicit():
    problem = _problem()
    problem["constraints"].append({
        "name": "impossible", "terms": [{"coefficient": 1, "powers": {}}],
        "sense": "==", "rhs": 99
    })
    result = solve_polynomial_problem(problem)
    assert result["candidate"]["status"] == "NO_FEASIBLE_SOLUTION"
    assert result["verification"]["status"] == "INFEASIBLE"


def test_conjecture_search_finds_counterexample():
    result = search_polynomial_conjecture({
        "variables": {"n": {"min": -2, "max": 2}},
        "claim": {"terms": [
            {"coefficient": 1, "powers": {"n": 2}},
        ], "sense": ">=", "rhs": 1},
    })
    assert result["status"] == "COUNTEREXAMPLE_FOUND"
    assert result["proof_status"] == "NOT_PROVED"
    assert result["claim_promotion_authorized"] is False


def test_no_counterexample_is_not_proof():
    result = search_polynomial_conjecture({
        "variables": {"n": {"min": 1, "max": 5}},
        "claim": {"terms": [
            {"coefficient": 1, "powers": {"n": 2}},
        ], "sense": ">=", "rhs": 1},
    })
    assert result["status"] == "NO_COUNTEREXAMPLE_IN_DECLARED_FINITE_DOMAIN"
    assert result["proof_status"] == "NOT_PROVED"


@pytest.mark.parametrize("bad", [
    {"coefficient": True, "powers": {}},
    {"coefficient": 1, "powers": {"z": 2}},
    {"coefficient": 1, "powers": {"x": -1}},
])
def test_invalid_terms_rejected(bad):
    problem = _problem()
    problem["objective"]["terms"] = [bad]
    assert validate_polynomial_problem(problem) 


def test_budget_exhaustion_fails_closed():
    with pytest.raises(PolynomialProblemError, match="exceeds max_states"):
        solve_polynomial_problem(_problem(), max_states=2)


def test_boolean_bounds_and_noninteger_coefficients_rejected():
    problem = _problem()
    problem["variables"]["x"]["min"] = True
    problem["objective"]["terms"][0]["coefficient"] = 1.5
    assert len(validate_polynomial_problem(problem)) >= 2


def test_model_is_not_mutated():
    problem = _problem()
    before = deepcopy(problem)
    solve_polynomial_problem(problem)
    assert problem == before


def test_polynomial_solver_emits_fail_closed_mathematical_assurance():
    result = solve_polynomial_problem(_problem())
    assurance = result["mathematical_assurance"]
    assert assurance["dossier"]["claim_type"] == "COMPUTATIONAL_OBSERVATION"
    assert assurance["assessment"]["eligible_for_review"] is False
    assert "INDEPENDENT_CHECK_NOT_PASSED" in assurance["assessment"]["blockers"]
    assert "EXECUTION_NOT_REPRODUCIBLE" in assurance["assessment"]["blockers"]
    assert assurance["dossier"]["class_evidence"]["execution_reproducible"] is False
    assert assurance["assessment"]["scientific_truth_asserted"] is False


def test_finite_conjecture_search_emits_conjecture_not_theorem():
    result = search_polynomial_conjecture({
        "variables": {"n": {"min": 1, "max": 5}},
        "claim": {"terms": [{"coefficient": 1, "powers": {"n": 2}}],
                  "sense": ">=", "rhs": 1},
    })
    assurance = result["mathematical_assurance"]
    assert assurance["dossier"]["claim_type"] == "CONJECTURE"
    assert assurance["dossier"]["class_evidence"]["disposition"] == "CONJECTURE"
    assert assurance["assessment"]["theorem_certified"] is False
    assert assurance["assessment"]["eligible_for_review"] is False
