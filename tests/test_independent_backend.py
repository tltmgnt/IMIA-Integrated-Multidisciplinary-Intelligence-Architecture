import pytest

from imia.experiment import create_experiment_record
from imia.independent_backend import (
    RecursiveEnumerationBackend,
    execute_cross_backend_reproduction,
)


def problem():
    return {
        "problem_id": "cross-backend-small",
        "title": "Bounded production planning",
        "variables": {"x": {"min": 0, "max": 3}, "y": {"min": 0, "max": 3}},
        "objective": {"sense": "max", "coefficients": {"x": 2, "y": 1}},
        "constraints": [
            {"name": "capacity", "coefficients": {"x": 1, "y": 1}, "sense": "<=", "rhs": 3}
        ],
    }


def test_recursive_backend_matches_primary_workflow_result_digest():
    record = create_experiment_record(problem())
    secondary = RecursiveEnumerationBackend().execute(problem())
    assert secondary["backend_id"] == "imia.recursive-bounded-backend"
    assert secondary["result_digest"] == record["result_digest"]
    assert secondary["result_projection"]["candidate"]["assignment"] == {"x": 3, "y": 0}
    assert secondary["scientific_truth_established"] is False


def test_cross_backend_reproduction_records_match_and_requires_review():
    p = problem()
    record = create_experiment_record(p)
    result = execute_cross_backend_reproduction(
        p, primary_record=record, execution_id="independent-run-2",
        execution_instance_id="worker-b", platform="linux-x86_64",
        runtime="python-3.11", environment={"image": "separate-test-image"},
    )
    assert result["comparison_status"] == "MATCH"
    assert result["requires_human_review"] is True
    assert result["knowledge_promoted"] is False
    assert result["empirical_replication_established"] is False


def test_cross_backend_refuses_problem_mismatch():
    p = problem()
    record = create_experiment_record(p)
    changed = problem()
    changed["problem_id"] = "different-problem"
    with pytest.raises(ValueError, match="does not match"):
        execute_cross_backend_reproduction(
            changed, primary_record=record, execution_id="run-2",
            execution_instance_id="worker-b", platform="linux",
            runtime="python-3.11",
        )


def test_recursive_backend_enforces_state_budget():
    with pytest.raises(ValueError, match="exceeds max_states"):
        RecursiveEnumerationBackend().execute(problem(), max_states=2)


def test_cross_backend_no_feasible_problem_matches_primary():
    p = problem()
    p["constraints"] = [
        {"name": "impossible", "coefficients": {"x": 1}, "sense": ">=", "rhs": 9}
    ]
    record = create_experiment_record(p)
    result = execute_cross_backend_reproduction(
        p, primary_record=record, execution_id="negative-run",
        execution_instance_id="worker-c", platform="linux",
        runtime="python-3.11",
    )
    assert result["comparison_status"] == "MATCH"
    assert result["reproduction"]["result_projection"]["candidate"]["status"] == "NO_FEASIBLE_SOLUTION"
