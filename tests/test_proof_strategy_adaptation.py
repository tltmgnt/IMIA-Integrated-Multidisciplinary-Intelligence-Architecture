"""Synthetic tests for evidence-aware proof-strategy adaptation."""
import unittest
from dataclasses import replace

from imia.proof_strategy_adaptation import (
    adapt_proof_strategies, create_strategy_registry, record_strategy_observation,
    register_strategy, validate_strategy_adaptation_report, validate_strategy_registry,
)

H, S, E = "a"*64, "b"*64, "c"*64
BIND = {"RH-v1": (1, H, S)}


class ProofStrategyAdaptationTests(unittest.TestCase):
    def setUp(self):
        self.registry = create_strategy_registry("registry")
        self.registry = register_strategy(self.registry, strategy_id="s1",
            problem_id="riemann", candidate_id="c1", statement_id="RH-v1",
            statement_version=1, statement_sha256=H, source_sha256=S,
            obligation_ids=("o1", "o2"), method="contradiction",
            description="Assume the negation and derive a contradiction.")

    def observe(self, registry=None, **kw):
        args = dict(observation_id="e1", strategy_id="s1", obligation_id="o1",
            outcome="PROMISING", evidence_polarity="SUPPORTS",
            evidence_sha256=E, resource_units=2, description="Synthetic observation.")
        args.update(kw)
        return record_strategy_observation(registry or self.registry, **args)

    def test_create_registry(self):
        self.assertEqual(self.registry.strategies, ())

    def test_register_strategy(self):
        self.assertEqual(self.registry.strategies[0].strategy_id, "s1")
        validate_strategy_registry(self.registry)

    def test_untried_strategy(self):
        r = adapt_proof_strategies("r1", self.registry, BIND, ("o1", "o2"))
        self.assertEqual(r.recommendations[0].status, "UNTRIED")

    def test_supporting_observation_promotes_planning_status(self):
        r = adapt_proof_strategies("r1", self.observe(), BIND, ("o1", "o2"))
        self.assertEqual(r.selected_strategy_id, "s1")
        self.assertEqual(r.recommendations[0].status, "PROMISING")

    def test_contradiction_challenges_strategy(self):
        registry = self.observe(outcome="INCONCLUSIVE", evidence_polarity="CONTRADICTS")
        r = adapt_proof_strategies("r1", registry, BIND, ("o1", "o2"))
        self.assertEqual(r.recommendations[0].status, "CHALLENGED")

    def test_support_and_contradiction_are_inconclusive(self):
        registry = self.observe()
        registry = self.observe(registry, observation_id="e2", obligation_id="o2",
            outcome="INCONCLUSIVE", evidence_polarity="CONTRADICTS")
        r = adapt_proof_strategies("r1", registry, BIND, ("o1", "o2"))
        self.assertEqual(r.recommendations[0].status, "INCONCLUSIVE")

    def test_failed_strategy_preserved(self):
        registry = self.observe(outcome="FAILED", evidence_polarity="NEUTRAL")
        r = adapt_proof_strategies("r1", registry, BIND, ("o1", "o2"))
        self.assertEqual(r.recommendations[0].status, "FAILED")

    def test_stale_binding_blocks_strategy(self):
        registry = self.observe()
        r = adapt_proof_strategies("r1", registry, {"RH-v1": (2, E, S)}, ("o1", "o2"))
        self.assertEqual(r.recommendations[0].status, "BLOCKED")

    def test_unknown_obligation_blocks_strategy(self):
        r = adapt_proof_strategies("r1", self.registry, BIND, ("o1",))
        self.assertEqual(r.recommendations[0].status, "BLOCKED")

    def test_supersession_preserves_prior_strategy(self):
        registry = register_strategy(self.registry, strategy_id="s2",
            problem_id="riemann", candidate_id="c1", statement_id="RH-v1",
            statement_version=1, statement_sha256=H, source_sha256=S,
            obligation_ids=("o1",), method="induction", description="Alternative.",
            parent_strategy_ids=("s1",), supersedes_strategy_id="s1")
        rows = {x.strategy_id: x.status for x in adapt_proof_strategies(
            "r1", registry, BIND, ("o1", "o2")).recommendations}
        self.assertEqual(rows["s1"], "BLOCKED")

    def test_rejects_observation_outside_strategy_scope(self):
        with self.assertRaises(ValueError):
            self.observe(obligation_id="unknown")

    def test_report_integrity_and_no_proof_promotion(self):
        report = adapt_proof_strategies("r1", self.observe(), BIND, ("o1", "o2"))
        validate_strategy_adaptation_report(report)
        with self.assertRaises(ValueError):
            validate_strategy_adaptation_report(replace(report, theorem_resolution="PROVEN"))


if __name__ == "__main__":
    unittest.main()
