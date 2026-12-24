import pytest
from imia.adaptive_policy_gate import PolicyBenchmarkObservation
from imia.experiment_design import ExperimentDesignCandidate
from imia.experiment_evaluation import ExperimentOutcomeForecast
from imia.experiment_research_integration import ComputationalExperimentSpec
from imia.research_campaign import (
    ResearchHypothesis, ResearchQuestion, create_campaign, register_question,
    register_hypothesis, register_candidate, rank_and_enqueue, execute_next,
    evaluate_result, review_policy_change, reprioritize_with_explicit_assessments,
)


def candidate(candidate_id="c1", task_id="t1", problem=None):
    return ExperimentDesignCandidate(
        candidate_id=candidate_id, hypothesis_id="h1",
        spec=ComputationalExperimentSpec(task_id=task_id, question="Find a bounded feasible assignment",
            problem=problem or {"problem_id": "campaign-test", "title": "Small bounded model",
                "variables": {"x": {"min": 0, "max": 1}},
                "objective": {"sense": "min", "coefficients": {"x": 1}},
                "constraints": []}),
        assumptions=("finite domain",), variables=("x",),
        expected_outcomes=("candidate", "no candidate"), measured_outputs=("status",),
        expected_information_gain=0.8, hypothesis_relevance=0.8,
        execution_feasibility=0.9, risk=0.1)


def ready_campaign():
    c = create_campaign("campaign-1", budget=10)
    c = register_question(c, ResearchQuestion("q1", "Can a feasible assignment be found?"))
    c = register_hypothesis(c, ResearchHypothesis("h1", "q1", "A feasible assignment exists"))
    return register_candidate(c, candidate())


def test_registration_lineage_and_ordered_events():
    c = ready_campaign()
    assert c.hypotheses[0].question_id == "q1"
    assert c.candidates[0].hypothesis_id == "h1"
    assert [e.sequence for e in c.events] == [1, 2, 3]


def test_rejects_hypothesis_without_registered_question():
    c = create_campaign("c")
    with pytest.raises(ValueError, match="registered question"):
        register_hypothesis(c, ResearchHypothesis("h", "missing", "claim"))


def test_rank_enqueue_respects_budget_and_selects_candidate():
    c, ranking = rank_and_enqueue(ready_campaign())
    assert ranking["selected_candidate_id"] == "c1"
    assert c.plan.tasks[0].task_type == "COMPUTATIONAL_EXPERIMENT"


def test_execute_next_runs_supported_experiment_and_retains_result():
    c, _ = rank_and_enqueue(ready_campaign())
    c, result = execute_next(c)
    assert result["outcome"] in {"REPRODUCED_FEASIBLE_CANDIDATE", "REPRODUCED_NO_FEASIBLE_CANDIDATE"}
    assert c.results[0]["task_id"] == "t1"


def test_execution_failure_is_retained():
    invalid = {"problem_id": "invalid", "title": "Invalid model",
        "variables": {}, "objective": {"sense": "min", "coefficients": {}},
        "constraints": []}
    c = ready_campaign()
    from dataclasses import replace
    c = replace(c, candidates=(candidate(problem=invalid),))
    c, _ = rank_and_enqueue(c)
    c, result = execute_next(c)
    assert result["outcome"] == "EXECUTION_FAILED"


def test_missing_forecast_remains_not_evaluable():
    c, _ = rank_and_enqueue(ready_campaign())
    c, _ = execute_next(c)
    c, evaluation = evaluate_result(c, "t1")
    assert evaluation["evaluation_status"] == "NOT_EVALUABLE"
    assert evaluation["model_updated"] is False


def test_explicit_forecast_is_scored():
    c, _ = rank_and_enqueue(ready_campaign())
    c, result = execute_next(c)
    labels = ("REPRODUCED_FEASIBLE_CANDIDATE", "REPRODUCED_NO_FEASIBLE_CANDIDATE",
              "EXECUTION_FAILED", "REPLAY_INVALID", "REPLAY_DIVERGED")
    forecast = ExperimentOutcomeForecast(candidate_id="c1",
        probabilities=tuple((label, 0.8 if label == result["outcome"] else 0.05) for label in labels))
    c, evaluation = evaluate_result(c, "t1", forecast=forecast)
    assert evaluation["evaluation_status"] == "SCORED"


def test_policy_review_is_review_only():
    c = ready_campaign()
    rows = [PolicyBenchmarkObservation(f"tr{i}", p, "TRAIN", 0.3 if p == "base" else 0.25)
            for i in range(10) for p in ("base", "candidate")]
    rows += [PolicyBenchmarkObservation(f"ho{i}", p, "HOLDOUT", 0.3 if p == "base" else 0.25)
             for i in range(20) for p in ("base", "candidate")]
    c, review = review_policy_change(c, rows, baseline_policy_id="base",
        candidate_policy_id="candidate", minimum_train_cases=10,
        minimum_holdout_cases=20, minimum_improvement=0.01)
    assert review["gate_status"] == "ELIGIBLE_FOR_INDEPENDENT_REVIEW"
    assert review["policy_activated"] is False


def test_reprioritization_requires_explicit_assessments():
    c = reprioritize_with_explicit_assessments(ready_campaign(), {"c1": {
        "expected_information_gain": 0.2, "hypothesis_relevance": 0.9,
        "execution_feasibility": 0.8, "risk": 0.1}})
    assert c.candidates[0].expected_information_gain == 0.2


def test_duplicate_question_is_rejected():
    c = ready_campaign()
    with pytest.raises(ValueError, match="duplicate question"):
        register_question(c, ResearchQuestion("q1", "duplicate"))



def test_existing_higher_priority_task_defers_campaign_candidate_without_mutation():
    from dataclasses import replace
    from imia.adaptive_research import ResearchTask
    c = ready_campaign()
    c = replace(c, plan=replace(c.plan, tasks=(
        ResearchTask("urgent", "Investigate urgent issue", priority=10),
    ), next_sequence=2))
    c, _ = rank_and_enqueue(c)
    before = c
    c, result = execute_next(c)
    assert result["decision"] == "DEFERRED_BY_EXISTING_QUEUE_PRIORITY"
    assert result["selected_task_id"] == "urgent"
    assert c == before
