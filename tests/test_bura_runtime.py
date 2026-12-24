from imia.bura import (
    BURAPlan, BoundedFoundation, ResearchFrontierItem, add_frontier_item,
)
from imia.bura_runtime import BURAResearchRuntime
from imia.open_ended_research_orchestrator import OpenEndedResearchOrchestrator


def _plan():
    foundation = BoundedFoundation(
        foundation_id="seed", domain="mathematics",
        seed_problem="finite seed instance",
        scope_statement="explicitly bounded initial problem",
        validation_state="BOUNDED_VALIDATED",
    )
    plan = BURAPlan(foundation=foundation, cycle_budget=4, cycle_limit=2)
    return add_frontier_item(plan, ResearchFrontierItem(
        item_id="frontier-1", question="Explore a broader class",
        scope="broader class outside seed limits",
        relation_to_seed="EXTENDS_SEED", rationale="test expansion",
        estimated_cost=2,
    ))


def test_runtime_executes_finite_cycle_and_retains_followup():
    def explore(context):
        return {"new_questions": ["Investigate a counterexample family"]}
    def hypotheses(context):
        return {"hypotheses": ["candidate only"]}

    orchestrator = OpenEndedResearchOrchestrator(
        adapters={"EXPLORE": explore, "GENERATE_HYPOTHESIS": hypotheses},
        total_budget=20, max_questions=20,
    )
    runtime = BURAResearchRuntime(_plan(), orchestrator, follow_up_estimated_cost=1)
    result = runtime.run_cycle("cycle-1")
    assert result["decision"] == "CYCLE_FINISHED"
    assert result["processed_question_count"] == 1
    assert result["session"]["audit_valid"] is True
    assert len(result["new_frontier_item_ids"]) == 1
    followup = next(
        item for item in runtime.plan.frontier
        if item.item_id == result["new_frontier_item_ids"][0]
    )
    assert followup.parent_item_id == "frontier-1"
    assert followup.status == "PROPOSED"
    original = next(item for item in runtime.plan.frontier if item.item_id == "frontier-1")
    assert original.status == "INCONCLUSIVE"
    assert result["knowledge_promoted"] is False
    assert result["infinite_computation"] is False


def test_runtime_clamps_execution_to_bura_cycle_budget():
    def explore(context):
        return {"observed": True}
    def hypotheses(context):
        return {"candidate": "unverified"}

    orchestrator = OpenEndedResearchOrchestrator(
        adapters={"EXPLORE": explore, "GENERATE_HYPOTHESIS": hypotheses},
        total_budget=100, max_questions=100,
    )
    plan = _plan()
    runtime = BURAResearchRuntime(plan, orchestrator)
    result = runtime.run_cycle("cycle-budget")
    assert result["frontier_reserved_cost"] == 2
    assert result["orchestrator_execution_budget"] == 2
    assert result["combined_cycle_budget_ceiling"] <= plan.cycle_budget
    assert result["session"]["spent"] <= result["orchestrator_execution_budget"]


def test_no_affordable_frontier_does_not_start_execution():
    orchestrator = OpenEndedResearchOrchestrator(
        adapters={}, total_budget=10, max_questions=10,
    )
    plan = _plan()
    runtime = BURAResearchRuntime(plan, orchestrator)
    runtime.plan = BURAPlan(
        foundation=plan.foundation, frontier=plan.frontier,
        cycle_budget=0, cycle_limit=1,
    )
    result = runtime.run_cycle("no-budget")
    assert result["execution_started"] is False
