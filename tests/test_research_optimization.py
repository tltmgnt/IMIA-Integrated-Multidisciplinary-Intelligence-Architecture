"""Synthetic tests for continuous research optimization."""
import unittest

from imia.research_optimization import (
    create_registry, optimize_research, record_observation, register_action,
    validate_optimization_report, validate_registry,
)

H = "a" * 64
B = "b" * 64
C = "c" * 64


def action(registry, action_id="a1", cost=2.0, dependencies=(), **overrides):
    values = dict(problem_id="riemann_hypothesis", candidate_id="cand1",
        statement_id="stmt1", statement_version=1, statement_sha256=H,
        source_sha256=B, action_type="LEMMA_SEARCH", description="Investigate a scoped lemma",
        resource_units=cost, research_relevance=0.8, uncertainty_reduction=0.7,
        dependency_readiness=1.0, execution_feasibility=0.8, exploration_value=0.6,
        dependencies=dependencies)
    values.update(overrides)
    return register_action(registry, action_id=action_id, **values)


class ResearchOptimizationTests(unittest.TestCase):
    def test_empty_registry_returns_empty_report(self):
        report = optimize_research("r", create_registry("registry"), budget_units=5)
        self.assertEqual(report.selected_action_ids, ())
        validate_optimization_report(report)

    def test_register_action(self):
        registry = action(create_registry("registry"))
        validate_registry(registry)
        self.assertEqual(len(registry.actions), 1)

    def test_duplicate_action_rejected(self):
        registry = action(create_registry("registry"))
        with self.assertRaises(ValueError):
            action(registry)

    def test_cycle_rejected(self):
        registry = action(create_registry("registry"), "a1", dependencies=("a2",))
        with self.assertRaises(ValueError):
            action(registry, "a2", dependencies=("a1",))

    def test_dependency_must_share_candidate_and_statement(self):
        registry = action(create_registry("registry"))
        with self.assertRaises(ValueError):
            action(registry, "a2", dependencies=("a1",), candidate_id="other")

    def test_record_supporting_reproduced_observation(self):
        registry = action(create_registry("registry"))
        registry = record_observation(registry, observation_id="o1", action_id="a1",
            outcome="PROMISING", polarity="SUPPORTS", reproducibility="REPRODUCED",
            evidence_sha256=C, note="Independent reproduction recorded")
        report = optimize_research("r", registry, budget_units=5)
        row = report.recommendations[0]
        self.assertEqual(row.status, "EVIDENCE_BACKED_EXPLOIT")

    def test_contradiction_blocks_selection(self):
        registry = action(create_registry("registry"))
        registry = record_observation(registry, observation_id="o1", action_id="a1",
            outcome="INCONCLUSIVE", polarity="CONTRADICTS", reproducibility="INCONCLUSIVE",
            evidence_sha256=C, note="Contradiction needs review")
        report = optimize_research("r", registry, budget_units=5)
        self.assertEqual(report.selected_action_ids, ())

    def test_divergent_reproduction_blocks_selection(self):
        registry = action(create_registry("registry"))
        registry = record_observation(registry, observation_id="o1", action_id="a1",
            outcome="INCONCLUSIVE", polarity="NEUTRAL", reproducibility="DIVERGENT",
            evidence_sha256=C, note="Rerun diverged")
        self.assertEqual(optimize_research("r", registry, budget_units=5).selected_action_ids, ())

    def test_untried_action_is_exploration_candidate(self):
        registry = action(create_registry("registry"))
        report = optimize_research("r", registry, budget_units=5)
        self.assertEqual(report.recommendations[0].status, "EXPLORATION_CANDIDATE")

    def test_budget_prevents_overspend(self):
        registry = action(create_registry("registry"), "a1", cost=3)
        registry = action(registry, "a2", cost=3)
        report = optimize_research("r", registry, budget_units=3)
        self.assertEqual(len(report.selected_action_ids), 1)
        self.assertEqual(report.allocated_units, 3)

    def test_completed_action_excluded(self):
        registry = action(create_registry("registry"))
        report = optimize_research("r", registry, budget_units=5, completed_action_ids=("a1",))
        self.assertEqual(report.selected_action_ids, ())

    def test_uncompleted_dependency_blocks(self):
        registry = action(create_registry("registry"), "a1")
        registry = action(registry, "a2", dependencies=("a1",))
        report = optimize_research("r", registry, budget_units=5)
        self.assertNotIn("a2", report.selected_action_ids)

    def test_stale_binding_blocks(self):
        registry = action(create_registry("registry"))
        report = optimize_research("r", registry, budget_units=5,
            current_bindings={"stmt1": (2, C, B)})
        self.assertEqual(report.selected_action_ids, ())

    def test_failed_only_observation_blocks(self):
        registry = action(create_registry("registry"))
        registry = record_observation(registry, observation_id="o1", action_id="a1",
            outcome="FAILED", polarity="NEUTRAL", reproducibility="INCONCLUSIVE",
            evidence_sha256=C, note="Attempt failed")
        self.assertEqual(optimize_research("r", registry, budget_units=5).selected_action_ids, ())

    def test_proof_state_is_not_promoted(self):
        report = optimize_research("r", action(create_registry("registry")), budget_units=5)
        self.assertEqual(report.proof_validity, "NOT_VERIFIED")
        self.assertEqual(report.theorem_resolution, "NOT_ASSESSED")
        self.assertFalse(report.claim_state_mutated)

    def test_report_tampering_rejected(self):
        report = optimize_research("r", action(create_registry("registry")), budget_units=5)
        object.__setattr__(report, "allocated_units", 99)
        with self.assertRaises(ValueError):
            validate_optimization_report(report)


if __name__ == "__main__":
    unittest.main()
