import pytest

from imia.adaptive_research import ResearchPlan, ResearchTask, select_next_task
from imia.experiment_research_integration import (
    ComputationalExperimentSpec,
    enqueue_computational_experiment,
    execute_computational_experiment,
)


def feasible_problem():
    return {
        "problem_id": "w3-12-feasible",
        "title": "Small bounded optimization",
        "variables": {"x": {"min": 0, "max": 3}, "y": {"min": 0, "max": 3}},
        "objective": {"sense": "max", "coefficients": {"x": 2, "y": 1}},
        "constraints": [
            {"name": "capacity", "coefficients": {"x": 1, "y": 1}, "sense": "<=", "rhs": 3}
        ],
    }


def infeasible_problem():
    problem = feasible_problem()
    problem["problem_id"] = "w3-12-infeasible"
    problem["constraints"] = [
        {"name": "impossible", "coefficients": {"x": 1}, "sense": ">=", "rhs": 9}
    ]
    return problem


def running_plan(spec):
    plan = enqueue_computational_experiment(ResearchPlan(budget=10), spec)
    selected = select_next_task(plan)
    assert selected["decision"] == "SELECTED"
    from imia.adaptive_research import ResearchTask
    return ResearchPlan(
        tasks=tuple(ResearchTask(**item) for item in selected["plan"]["tasks"]),
        budget=selected["plan"]["budget"],
        spent=selected["plan"]["spent"],
        reserved=selected["plan"]["reserved"],
        next_sequence=selected["plan"]["next_sequence"],
    )


def test_experiment_runs_through_existing_engine_and_replays():
    spec = ComputationalExperimentSpec(
        "exp-1", "Find a feasible optimum", feasible_problem(), estimated_cost=2
    )
    result = execute_computational_experiment(running_plan(spec), spec)
    assert result["outcome"] == "REPRODUCED_FEASIBLE_CANDIDATE"
    assert result["replay"]["valid"] and result["replay"]["reproduced"]
    assert result["candidate_status"] == "CANDIDATE"
    assert result["verification_status"] == "PASS"
    assert result["knowledge_promoted"] is False
    task = result["task_plan"]["tasks"][0]
    assert task["status"] == "COMPLETED"
    assert task["outcome_note"] == "REPRODUCED_FEASIBLE_CANDIDATE"


def test_no_feasible_candidate_is_preserved_as_reproduced_negative_result():
    spec = ComputationalExperimentSpec(
        "exp-2", "Check an infeasible encoded domain", infeasible_problem()
    )
    result = execute_computational_experiment(running_plan(spec), spec)
    assert result["outcome"] == "REPRODUCED_NO_FEASIBLE_CANDIDATE"
    assert result["candidate_status"] == "NO_FEASIBLE_SOLUTION"
    assert result["verification_status"] == "INFEASIBLE"
    assert result["replay"]["reproduced"]
    assert result["task_plan"]["tasks"][0]["status"] == "COMPLETED"


def test_invalid_problem_is_retained_as_failed_task_outcome():
    problem = feasible_problem()
    problem["variables"] = {}
    spec = ComputationalExperimentSpec("exp-3", "Invalid model", problem)
    result = execute_computational_experiment(running_plan(spec), spec)
    assert result["outcome"] == "EXECUTION_FAILED"
    assert result["experiment_record"] is None
    assert result["task_plan"]["tasks"][0]["status"] == "FAILED"
    assert "variables must be a non-empty object" in result["errors"][0]


def test_task_must_be_running_and_have_experiment_type():
    spec = ComputationalExperimentSpec("exp-4", "Question", feasible_problem())
    queued = enqueue_computational_experiment(ResearchPlan(), spec)
    with pytest.raises(ValueError, match="RUNNING"):
        execute_computational_experiment(queued, spec)

    other = ResearchPlan()
    from imia.adaptive_research import add_research_task
    other = add_research_task(other, ResearchTask("exp-4", "Question", task_type="INVESTIGATION"))
    selected = select_next_task(other)
    running = ResearchPlan(
        tasks=tuple(ResearchTask(**item) for item in selected["plan"]["tasks"]),
        budget=selected["plan"]["budget"],
        spent=selected["plan"]["spent"],
        reserved=selected["plan"]["reserved"],
        next_sequence=selected["plan"]["next_sequence"],
    )
    with pytest.raises(ValueError, match="COMPUTATIONAL_EXPERIMENT"):
        execute_computational_experiment(running, spec)


def test_follow_up_tasks_survive_negative_experiment_outcome():
    spec = ComputationalExperimentSpec(
        "exp-5", "Check infeasibility", infeasible_problem(), estimated_cost=1
    )
    followup = ResearchTask(
        "exp-5-review", "Review model assumptions", task_type="REVIEW",
        parent_task_id="exp-5", evidence_state="UNVERIFIED"
    )
    result = execute_computational_experiment(
        running_plan(spec), spec, follow_up_tasks=(followup,)
    )
    tasks = result["task_plan"]["tasks"]
    assert len(tasks) == 2
    assert tasks[1]["parent_task_id"] == "exp-5"
    assert tasks[1]["status"] == "QUEUED"
    assert tasks[1]["evidence_state"] == "UNVERIFIED"


def test_spec_rejects_invalid_budget_and_non_json_environment():
    with pytest.raises(ValueError, match="max_states"):
        ComputationalExperimentSpec(
            "exp-6", "Bad budget", feasible_problem(), max_states=0
        ).to_task()
    with pytest.raises(ValueError, match="environment"):
        ComputationalExperimentSpec(
            "exp-7", "Bad environment", feasible_problem(),
            environment={"not_json": object()},
        ).to_task()
