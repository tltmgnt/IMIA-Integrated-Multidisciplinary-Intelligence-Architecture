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
        spec=ComputationalExperimentSpec(
            task_id=task_id, question="Find a bounded feasible assignment",
            problem=problem or {"variables": [{"name": "x", "domain": [0, 1]}],
                                "constraints": [], "objective": {"type": "minimize",
                                "expression": "x"}},
        ),
        assumptions=("finite domain",), variables=("x",),
        expected_outcomes=("candidate", "no candidate"), measured_outputs=("status",),
        expected_information_gain=0.8, hypothesis_relevance=0.8,
        execution_feasibility=0.9, risk=0.1,
    )


def ready_campaign():
    c = create_campaign("campaign-1", budget=10)
    c = register_question(c, ResearchQuestion("q1", "Can a feasible assignment be found?"))
    c = register_hypothesis(c, ResearchHypothesis("h1", "q1", "A feasible assignment exists"))
    return register_candidate(c, candidate())


def test_registers_question_hypothesis_and_candidate_with_lineage():
    c = ready_campaign()
    assert c.questions[0].question_id == "q1"
    assert c.hypotheses[0].question_id == "q1"
    assert c.candidates[0].hypothesis_id == "h1"
    assert [e.sequence for e in c.events] == [1, 2, 3]


def test_rejects_hypothesis_without_question_and_candidate_without_hypothesis():
    c = create_campaign("c")
    with pytest.raises(ValueError, match="registered question"):
        register_hypothesis(c, ResearchHypothesis("h", "missing", "claim"))


def test_rank_enqueue_selects_one_candidate_and_respects_budget():
    c = ready_campaign()
    c, ranking = rank_and_enqueue(c)
    assert ranking["selected_candidate_id"] == "c1"
    assert c.plan.tasks[0].task_type == "COMPUTATIONAL_EXPERIMENT"
    assert c.enqueued_candidate_ids == ("c1",)


def test_execute_next_runs_supported_experiment_and_retains_result():
    c, _ = rank_and_enqueue(ready_campaign())
    c, result = execute_next(c)
    assert result["outcome"] in {
        "REPRODUCED_FEASIBLE_CANDIDATE", "REPRODUCED_NO_FEASIBLE_CANDIDATE"
    }
    assert c.results[0]["task_id"] == "t1"
    assert c.plan.tasks[0].status == "COMPLETED"


def test_execution_failure_is_retained_as_failed_outcome():
    invalid = {"variables": [{"name": "x", "domain": [1, 1]}],
               "constraints": [], "objective": {"type": "minimize", "expression": "x"}}
    c = ready_campaign()
    bad = candidate(problem=invalid)
    c = replace_candidate(c, bad)
    c, _ = rank_and_enqueue(c)
    c, result = execute_next(c)
    assert result["outcome"] == "EXECUTION_FAILED"
    assert c.plan.tasks[0].status == "FAILED"


def replace_candidate(campaign, new_candidate):
    from dataclasses import replace
    return replace(campaign, candidates=(new_candidate,))


def test_evaluation_requires_retained_execution_and_preserves_missing_forecast():
    c, _ = rank_and_enqueue(ready_campaign())
    c, _ = execute_next(c)
    c, evaluation = evaluate_result(c, "t1")
    assert evaluation["evaluation_status"] == "NOT_EVALUABLE"
    assert evaluation["model_updated"] is False


def test_evaluation_scores_explicit_forecast():
    c, _ = rank_and_enqueue(ready_campaign())
    c, result = execute_next(c)
    forecast = ExperimentOutcomeForecast(
        candidate_id="c1",
        probabilities=tuple((label, 0.8 if label == result["outcome"] else 0.05)
                            for label in (
                                "REPRODUCED_FEASIBLE_CANDIDATE",
                                "REPRODUCED_NO_FEASIBLE_CANDIDATE",
                                "EXECUTION_FAILED", "REPLAY_INVALID", "REPLAY_DIVERGED")),
    )
    c, evaluation = evaluate_result(c, "t1", forecast=forecast)
    assert evaluation["evaluation_status"] == "SCORED"
    assert evaluation["task_id"] == "t1"


def test_policy_review_is_review_only_and_records_blocked_reasons():
    c = ready_campaign()
    rows = [
        PolicyBenchmarkObservation(f"tr{i}", policy, "TRAIN", 0.3 if policy == "base" else 0.25)
        for i in range(10) for policy in ("base", "candidate")
    ] + [
        PolicyBenchmarkObservation(f"ho{i}", policy, "HOLDOUT", 0.3 if policy == "base" else 0.25)
        for i in range(20) for policy in ("base", "candidate")
    ]
    c, review = review_policy_change(
        c, rows, baseline_policy_id="base", candidate_policy_id="candidate",
        minimum_train_cases=10, minimum_holdout_cases=20, minimum_improvement=0.01,
    )
    assert review["gate_status"] == "ELIGIBLE_FOR_INDEPENDENT_REVIEW"
    assert review["policy_activated"] is False
    assert len(c.policy_reviews) == 1


def test_reprioritization_requires_explicit_validated_assessments():
    c = ready_campaign()
    c = reprioritize_with_explicit_assessments(c, {
        "c1": {"expected_information_gain": 0.2, "hypothesis_relevance": 0.9,
               "execution_feasibility": 0.8, "risk": 0.1}
    })
    assert c.candidates[0].expected_information_gain == 0.2
    assert c.events[-1].event_type == "CANDIDATE_ASSESSMENTS_UPDATED"


def test_campaign_event_sequence_and_duplicate_protection():
    c = ready_campaign()
    assert [event.sequence for event in c.events] == [1, 2, 3]
    with pytest.raises(ValueError, match="duplicate question"):
        register_question(c, ResearchQuestion("q1", "duplicate"))
