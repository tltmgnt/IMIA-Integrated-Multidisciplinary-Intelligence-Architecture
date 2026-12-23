import pytest

from imia.adaptive_research import ResearchPlan
from imia.experiment_research_integration import ComputationalExperimentSpec
from imia.experiment_design import (
    ExperimentDesignCandidate,
    enqueue_selected_experiment,
    rank_experiment_designs,
)


def candidate(candidate_id, *, cost=2, information=0.8, relevance=0.9,
              feasibility=0.9, risk=0.1, hypothesis_id="H-1"):
    problem = {
        "problem_id": candidate_id,
        "title": "Bounded test model",
        "variables": {"x": {"min": 0, "max": 2}},
        "objective": {"sense": "max", "coefficients": {"x": 1}},
        "constraints": [],
    }
    return ExperimentDesignCandidate(
        candidate_id=candidate_id,
        hypothesis_id=hypothesis_id,
        spec=ComputationalExperimentSpec(
            task_id=f"task-{candidate_id}", question=f"Test {candidate_id}",
            problem=problem, estimated_cost=cost,
        ),
        assumptions=("The declared integer model is an acceptable abstraction.",),
        variables=("x",),
        expected_outcomes=("A feasible candidate is found.", "No feasible candidate is found."),
        measured_outputs=("candidate.status", "verification.status", "states_explored"),
        expected_information_gain=information,
        hypothesis_relevance=relevance,
        execution_feasibility=feasibility,
        risk=risk,
    )


def test_ranks_candidates_deterministically_and_selects_highest_score():
    a = candidate("A", information=0.4)
    b = candidate("B", information=0.9)
    result = rank_experiment_designs((a, b), budget=5)
    assert result["selected_candidate_id"] == "B"
    assert [item["candidate_id"] for item in result["ranked_candidates"]] == ["B", "A"]
    assert result["selection_is_automatic_execution"] is False
    assert result["score_is_calibrated_probability"] is False


def test_budget_and_score_threshold_exclude_candidates():
    affordable = candidate("affordable", cost=2)
    too_expensive = candidate("expensive", cost=8)
    result = rank_experiment_designs(
        (affordable, too_expensive), budget=3, minimum_score=0.99
    )
    assert result["selected_candidate_id"] is None
    assert all(item["selection_status"] == "NOT_SELECTED"
               for item in result["ranked_candidates"])


def test_tie_breaking_uses_cost_then_candidate_id():
    a = candidate("A", cost=3)
    b = candidate("B", cost=2)
    result = rank_experiment_designs((a, b), budget=5)
    assert result["selected_candidate_id"] == "B"


def test_invalid_scores_and_duplicate_ids_fail_closed():
    with pytest.raises(ValueError, match="expected_information_gain"):
        rank_experiment_designs((candidate("A", information=1.2),), budget=5)
    with pytest.raises(ValueError, match="duplicate candidate_id"):
        rank_experiment_designs((candidate("A"), candidate("A")), budget=5)


def test_invalid_budget_and_missing_design_assumptions_rejected():
    item = candidate("A")
    bad = ExperimentDesignCandidate(
        **{**item.__dict__, "assumptions": ()}
    )
    with pytest.raises(ValueError, match="assumptions"):
        rank_experiment_designs((bad,), budget=5)
    with pytest.raises(ValueError, match="budget"):
        rank_experiment_designs((item,), budget=-1)


def test_score_is_heuristic_not_calibrated_information_gain():
    result = rank_experiment_designs((candidate("A"),), budget=5)
    assert result["ranking_method"] == "declared_weighted_heuristic_v1"
    assert result["score_is_calibrated_probability"] is False
    assert result["scientific_truth_established"] is False


def test_selected_design_is_enqueued_into_adaptive_research_plan():
    result = rank_experiment_designs(
        (candidate("A"), candidate("B", information=0.95)), budget=5
    )
    plan = enqueue_selected_experiment(ResearchPlan(budget=5), result, priority=4)
    assert len(plan.tasks) == 1
    assert plan.tasks[0].task_id == "task-B"
    assert plan.tasks[0].task_type == "COMPUTATIONAL_EXPERIMENT"
    assert plan.tasks[0].status == "QUEUED"
    assert plan.tasks[0].priority == 4


def test_no_eligible_candidate_cannot_be_enqueued():
    result = rank_experiment_designs((candidate("A", cost=20),), budget=2)
    with pytest.raises(ValueError, match="no eligible"):
        enqueue_selected_experiment(ResearchPlan(), result)
