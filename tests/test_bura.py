from dataclasses import replace

import pytest

from imia.bura import (
    BURAPlan, BoundedFoundation, ResearchFrontierItem,
    add_frontier_item, assess_frontier,
)


def foundation():
    return BoundedFoundation(
        foundation_id="seed-3sat", domain="computational-complexity",
        seed_problem="bounded 3-SAT instance family",
        scope_statement="finite instances up to declared variable and clause limits",
        assumptions=("CNF input",), validation_state="BOUNDED_VALIDATED",
        evidence_refs=("dataset:fixture-v1",),
    )


def item(item_id, scope, cost, relation="EXTENDS_SEED"):
    return ResearchFrontierItem(
        item_id=item_id, question=f"Investigate {scope}",
        scope=scope, relation_to_seed=relation,
        rationale="candidate follow-up generated from a bounded result",
        estimated_cost=cost,
    )


def test_frontier_can_expand_beyond_seed_scope():
    plan = BURAPlan(foundation=foundation(), cycle_budget=5, cycle_limit=3)
    plan = add_frontier_item(plan, item("f1", "parameterized complexity", 2))
    result = assess_frontier(plan)
    assert result["decision"] == "READY"
    assert result["selected"][0]["scope"] == "parameterized complexity"
    assert result["infinite_computation"] is False


def test_cycle_respects_finite_budget_and_count():
    plan = BURAPlan(foundation=foundation(), cycle_budget=3, cycle_limit=1)
    plan = add_frontier_item(plan, item("f1", "scope A", 2))
    plan = add_frontier_item(plan, item("f2", "scope B", 1))
    plan = add_frontier_item(plan, item("f3", "scope C", 0))
    result = assess_frontier(plan)
    assert result["selected_count"] == 1
    assert result["unselected_count"] == 2
    assert result["unspent_cycle_budget"] == 1


def test_invalid_or_duplicate_frontier_items_fail_closed():
    plan = BURAPlan(foundation=foundation())
    plan = add_frontier_item(plan, item("f1", "scope A", 1))
    with pytest.raises(ValueError, match="duplicate"):
        add_frontier_item(plan, item("f1", "scope B", 1))
    invalid = replace(plan, cycle_budget=float("inf"))
    assert assess_frontier(invalid)["decision"] == "INVALID_PLAN"


def test_declared_foundation_is_not_silently_promoted():
    seed = replace(foundation(), validation_state="DECLARED")
    result = assess_frontier(BURAPlan(foundation=seed))
    assert result["foundation_state"] == "DECLARED"
    assert result["knowledge_promotion_authorized"] is False
