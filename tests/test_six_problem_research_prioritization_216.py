"""Tests for Milestone 216 research prioritization and resource allocation."""
import unittest
from dataclasses import replace

from imia.six_problem_research_prioritization_216 import (
    ResearchTask, build_research_allocation_plan, validate_research_allocation_plan,
)

P = "riemann_hypothesis"
CAPACITY = (("compute_hours", 10), ("reviewer_hours", 8))


def task(task_id, *, dependencies=(), impact=.8, compute=2, review=1):
    return ResearchTask(task_id, P, "EVIDENCE_GAP", f"Investigate {task_id}",
                        tuple(dependencies), impact, .7, .8, .6, .9,
                        (("compute_hours", compute), ("reviewer_hours", review)))


class ResearchPrioritizationTests(unittest.TestCase):
    def test_higher_weighted_priority_ranks_first(self):
        plan = build_research_allocation_plan(
            [task("lower", impact=.2), task("higher", impact=1.0)],
            resource_capacity=CAPACITY)
        self.assertEqual(plan.rankings[0].task_id, "higher")

    def test_allocates_within_resource_capacity(self):
        plan = build_research_allocation_plan(
            [task("a", compute=6), task("b", compute=6)],
            resource_capacity=CAPACITY)
        self.assertEqual(len(plan.selected_task_ids), 1)
        self.assertEqual(dict(plan.remaining_capacity)["compute_hours"], 4)

    def test_dependency_prerequisite_allocated_before_dependent(self):
        plan = build_research_allocation_plan(
            [task("followup", dependencies=("prereq",), impact=1.0),
             task("prereq", impact=.1)],
            resource_capacity=CAPACITY)
        self.assertEqual(plan.selected_task_ids, ("prereq", "followup"))

    def test_uncompleted_dependency_blocks_dependent(self):
        plan = build_research_allocation_plan(
            [task("followup", dependencies=("prereq",)),
             task("prereq", compute=20)],
            resource_capacity=CAPACITY)
        decision = {d.task_id: d for d in plan.decisions}["followup"]
        self.assertFalse(decision.selected)
        self.assertIn("BLOCKED_BY_DEPENDENCY:prereq", decision.reason)

    def test_completed_dependency_is_respected(self):
        plan = build_research_allocation_plan(
            [task("prereq"), task("followup", dependencies=("prereq",))],
            resource_capacity=CAPACITY, completed_task_ids=("prereq",))
        self.assertIn("followup", plan.selected_task_ids)

    def test_cycle_rejected(self):
        with self.assertRaises(ValueError):
            build_research_allocation_plan(
                [task("a", dependencies=("b",)), task("b", dependencies=("a",))],
                resource_capacity=CAPACITY)

    def test_unknown_dependency_rejected(self):
        with self.assertRaises(ValueError):
            build_research_allocation_plan(
                [task("a", dependencies=("missing",))], resource_capacity=CAPACITY)

    def test_invalid_score_rejected(self):
        with self.assertRaises(ValueError):
            build_research_allocation_plan(
                [replace(task("a"), urgency=1.5)], resource_capacity=CAPACITY)

    def test_non_finite_metrics_and_resource_values_rejected(self):
        with self.assertRaises(ValueError):
            build_research_allocation_plan(
                [replace(task("a"), urgency=float("nan"))], resource_capacity=CAPACITY)
        with self.assertRaises(ValueError):
            build_research_allocation_plan(
                [task("a")], resource_capacity=(("compute_hours", float("inf")), ("reviewer_hours", 2)))

    def test_unknown_resource_rejected(self):
        with self.assertRaises(ValueError):
            build_research_allocation_plan(
                [task("a", compute=1)], resource_capacity=(("compute_hours", 5),))

    def test_plan_digest_and_proof_state_invariant(self):
        plan = build_research_allocation_plan([task("a")], resource_capacity=CAPACITY)
        self.assertTrue(validate_research_allocation_plan(plan))
        self.assertEqual(plan.proof_validity, "NOT_VERIFIED")
        self.assertEqual(plan.theorem_resolution, "NOT_ASSESSED")
        self.assertFalse(plan.claim_state_mutated)
        with self.assertRaises(ValueError):
            validate_research_allocation_plan(replace(plan, selected_task_ids=("fake",)))


if __name__ == "__main__":
    unittest.main()
