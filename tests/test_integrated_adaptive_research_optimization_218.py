"""Synthetic tests for Milestone 218 integrated adaptive optimization."""
from dataclasses import replace
import pytest

from imia.six_problem_research_prioritization_216 import ResearchTask
from imia.adaptive_research_feedback_controller_217 import ResearchObservation
from imia.integrated_adaptive_research_optimization_218 import (
    run_adaptive_research_optimization_cycle,
    validate_adaptive_research_optimization_cycle,
)

def tasks():
    return (
        ResearchTask("task-a", "riemann_hypothesis", "COMPUTATION", "Search candidate",
                     (), .8, .5, .8, .7, .8, (("cpu", 2),)),
        ResearchTask("task-b", "p_vs_np", "FORMALIZATION", "Formalize lemma",
                     (), .7, .6, .8, .7, .9, (("cpu", 2),)),
    )

def observation(task_id="task-a", oid="obs-1", actual=.1, blocker=False):
    return ResearchObservation(task_id, oid, "rev:abc", "evidence://item/1",
                               "2026-12-22T10:00:00Z", .8, actual, 4, 5, blocker)

def run(**kwargs):
    args = dict(tasks=tasks(), observations=(observation(),),
                resource_capacity=(("cpu", 4),), cycle_id="cycle-1")
    args.update(kwargs)
    return run_adaptive_research_optimization_cycle(**args)

def test_cycle_composes_all_three_stages():
    cycle = run()
    assert cycle.initial_plan.plan_sha256 == cycle.feedback_report.source_plan_sha256
    assert cycle.revised_plan.plan_sha256
    assert cycle.adjustments[0].task_id == "task-a"

def test_negative_feedback_reduces_urgency():
    cycle = run()
    change = cycle.adjustments[0]
    assert change.revised_urgency < change.original_urgency

def test_positive_feedback_can_raise_urgency():
    cycle = run(observations=(observation(actual=1.0, blocker=True),))
    assert cycle.adjustments[0].revised_urgency > cycle.adjustments[0].original_urgency

def test_stalled_task_reduces_feasibility():
    history = (observation(oid="old"),)
    cycle = run(history=history)
    change = cycle.adjustments[0]
    assert change.stalled
    assert change.revised_feasibility == pytest.approx(change.original_feasibility - .1)

def test_observation_does_not_mark_task_completed():
    cycle = run()
    assert "task-a" not in cycle.completed_task_ids
    assert "task-a" not in cycle.revised_plan.completed_task_ids

def test_only_explicit_completion_is_carried_forward():
    cycle = run(completed_task_ids=("task-b",))
    assert cycle.completed_task_ids == ("task-b",)
    assert cycle.revised_plan.completed_task_ids == ("task-b",)

def test_parent_digest_required_after_first_iteration():
    with pytest.raises(ValueError, match="require a lowercase SHA-256"):
        run(iteration=2)

def test_first_iteration_rejects_parent_digest():
    with pytest.raises(ValueError, match="first iteration"):
        run(parent_cycle_sha256="a" * 64)

def test_invalid_iteration_rejected():
    with pytest.raises(ValueError, match="positive integer"):
        run(iteration=0)

def test_cycle_digest_and_invariants_validate():
    cycle = run()
    assert validate_adaptive_research_optimization_cycle(cycle)
    assert cycle.proof_validity == "NOT_VERIFIED"
    assert cycle.theorem_resolution == "NOT_ASSESSED"
    assert cycle.claim_state_mutated is False

def test_tampering_detected():
    cycle = run()
    changed = replace(cycle, completed_task_ids=("task-a",))
    with pytest.raises(ValueError, match="digest mismatch|completed task ledger"):
        validate_adaptive_research_optimization_cycle(changed)

def test_unobserved_tasks_remain_unadjusted():
    cycle = run()
    assert all(item.task_id != "task-b" for item in cycle.adjustments)

def test_iteration_two_accepts_prior_cycle_reference():
    cycle = run(iteration=2, parent_cycle_sha256="b" * 64)
    assert cycle.iteration == 2
    assert cycle.parent_cycle_sha256 == "b" * 64
