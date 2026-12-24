import pytest

from imia.adaptive_research import ResearchPlan, ResearchTask, add_research_task
from imia.experiment_design import ExperimentDesignCandidate
from imia.experiment_evaluation import ExperimentOutcomeForecast, OUTCOMES
from imia.experiment_research_integration import ComputationalExperimentSpec
from imia.research_campaign_controller import CampaignRequest, run_campaign_cycle


def feasible_problem():
    return {
        "problem_id": "w3-16-feasible",
        "title": "Small bounded optimization",
        "variables": {"x": {"min": 0, "max": 3}, "y": {"min": 0, "max": 3}},
        "objective": {"sense": "max", "coefficients": {"x": 2, "y": 1}},
        "constraints": [{"name": "capacity", "coefficients": {"x": 1, "y": 1},
                         "sense": "<=", "rhs": 3}],
    }


def candidate():
    spec = ComputationalExperimentSpec(
        "w316-exp-1", "Find a feasible optimum in the encoded domain",
        feasible_problem(), estimated_cost=2,
    )
    return ExperimentDesignCandidate(
        candidate_id="candidate-1", hypothesis_id="hypothesis-1", spec=spec,
        assumptions=("integer variables", "declared finite bounds"),
        variables=("x", "y"),
        expected_outcomes=("REPRODUCED_FEASIBLE_CANDIDATE",
                           "REPRODUCED_NO_FEASIBLE_CANDIDATE"),
        measured_outputs=("candidate status", "objective value"),
        expected_information_gain=0.8, hypothesis_relevance=0.9,
        execution_feasibility=1.0, risk=0.1,
    )


def test_campaign_controller_selects_executes_replays_and_evaluates():
    probs = {label: (1.0 if label == "REPRODUCED_FEASIBLE_CANDIDATE" else 0.0)
             for label in OUTCOMES}
    request = CampaignRequest(
        campaign_id="campaign-1", research_question="Does the bounded model admit a candidate?",
        plan=ResearchPlan(budget=10), candidates=(candidate(),), design_budget=10,
    )
    result = run_campaign_cycle(
        request,
        forecasts=(ExperimentOutcomeForecast("candidate-1", tuple(probs.items())),),
    )
    assert result["cycle_status"] == "EXECUTED_AND_EVALUATED"
    assert result["execution"]["outcome"] == "REPRODUCED_FEASIBLE_CANDIDATE"
    assert result["execution"]["replay"]["reproduced"] is True
    assert result["evaluation"]["evaluation_status"] == "SCORED"
    assert result["task_plan"]["tasks"][0]["status"] == "COMPLETED"
    assert result["knowledge_promoted"] is False
    assert result["policy_activated"] is False


def test_campaign_preserves_existing_higher_priority_queue_work():
    existing = add_research_task(
        ResearchPlan(budget=10),
        ResearchTask("prior-task", "Review existing evidence", priority=10, estimated_cost=1),
    )
    request = CampaignRequest(
        campaign_id="campaign-2", research_question="Question",
        plan=existing, candidates=(candidate(),), design_budget=10,
    )
    result = run_campaign_cycle(request)
    assert result["cycle_status"] == "DEFERRED_BY_EXISTING_QUEUE_PRIORITY"
    assert result["execution"] is None


def test_campaign_blocks_when_no_design_is_eligible():
    item = candidate()
    expensive_spec = ComputationalExperimentSpec(
        item.spec.task_id, item.spec.question, item.spec.problem, estimated_cost=50,
    )
    expensive = ExperimentDesignCandidate(
        candidate_id=item.candidate_id, hypothesis_id=item.hypothesis_id,
        spec=expensive_spec, assumptions=item.assumptions, variables=item.variables,
        expected_outcomes=item.expected_outcomes, measured_outputs=item.measured_outputs,
        expected_information_gain=item.expected_information_gain,
        hypothesis_relevance=item.hypothesis_relevance,
        execution_feasibility=item.execution_feasibility, risk=item.risk,
    )
    request = CampaignRequest(
        campaign_id="campaign-3", research_question="Question",
        plan=ResearchPlan(budget=10), candidates=(expensive,), design_budget=10,
    )
    result = run_campaign_cycle(request)
    assert result["cycle_status"] == "NO_ELIGIBLE_EXPERIMENT"
    assert result["execution"] is None


def test_policy_gate_is_review_only_and_requires_complete_inputs():
    request = CampaignRequest(
        campaign_id="campaign-4", research_question="Question",
        plan=ResearchPlan(budget=10), candidates=(candidate(),), design_budget=10,
    )
    result = run_campaign_cycle(request, baseline_policy_id="baseline")
    assert result["policy_review"]["status"] == "BLOCKED"
    assert result["policy_activated"] is False


def test_duplicate_forecasts_rejected():
    request = CampaignRequest(
        campaign_id="campaign-5", research_question="Question",
        plan=ResearchPlan(budget=10), candidates=(candidate(),), design_budget=10,
    )
    forecast = ExperimentOutcomeForecast(
        "candidate-1", tuple((label, 1 / len(OUTCOMES)) for label in OUTCOMES)
    )
    with pytest.raises(ValueError, match="duplicate forecast"):
        run_campaign_cycle(request, forecasts=(forecast, forecast))
