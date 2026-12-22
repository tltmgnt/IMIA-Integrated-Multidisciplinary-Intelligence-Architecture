import unittest

from imia.candidate_refinement import RefinementFeedback, register_candidate, refine_candidate
from imia.investigation_priority import Estimate
from imia.proof_decomposition import Decomposition
from imia.proof_obligations import Obligation, State
from imia.structural_discovery import run_structural_discovery


def item(key, deps=()):
    return Obligation(key, "P", f"Statement {key}", "a" * 64, deps)


class StructuralDiscoveryTests(unittest.TestCase):
    def test_pipeline_connects_analysis_candidates_and_schedule(self):
        items = [item("T"), item("A"), item("B", ("A",))]
        before = [(x.state, list(x.evidence)) for x in items]
        result = run_structural_discovery(
            items, "T",
            (Decomposition("T", ("A", "B")),),
            {"T": Estimate(1, 2, 1)},
            available_prerequisites=frozenset({"A"}),
            max_attempts=5,
            max_per_wave=2,
        )
        self.assertEqual(result.root, "T")
                # Frontier tracks registered dependency edges, not proposed decomposition edges.
        self.assertEqual(result.frontier.reachable, ("T",))
        self.assertEqual({c.lemma_obligation for c in result.candidates.candidates},
                         {"A", "B"})
        self.assertEqual([t.candidate_id for t in result.schedule.tasks], ["A", "B"])
        self.assertEqual(result.status, "STRUCTURAL_PLAN_ONLY")
        self.assertEqual(result.proof_validity, "NOT_VERIFIED")
        self.assertEqual(result.schedule.proof_validity, "NOT_VERIFIED")
        self.assertEqual(before, [(x.state, list(x.evidence)) for x in items])

    def test_missing_assumptions_are_blocked(self):
        items = [item("T"), item("A")]
        result = run_structural_discovery(
            items, "T", (Decomposition("T", ("A",), ("H",)),),
        )
        self.assertEqual(result.schedule.tasks, ())
        self.assertIn("UNAVAILABLE_ASSUMPTION:H",
                      result.schedule.blocked[0].reasons)

    def test_decomposition_cycle_blocks_schedule(self):
        items = [item("T"), item("A")]
        result = run_structural_discovery(
            items, "T",
            (Decomposition("T", ("A",)), Decomposition("A", ("T",))),
        )
        self.assertTrue(result.decomposition.cycles)
        self.assertTrue(all("DECOMPOSITION_CYCLE" in b.reasons
                            for b in result.schedule.blocked))

    def test_refinement_history_is_validated_but_not_promoted(self):
        history, first = register_candidate("P", "P", "a" * 64)
        history, _ = refine_candidate(
            history, first.revision_id, "P and Q",
            (RefinementFeedback("INCONCLUSIVE", "review://1"),),
        )
        result = run_structural_discovery(
            [item("T")], "T", (), refinement_registry=history,
        )
        self.assertEqual(result.refinement_count, 2)
        self.assertEqual(result.proof_validity, "NOT_VERIFIED")

    def test_rejects_invalid_root_or_budget(self):
        with self.assertRaises(ValueError):
            run_structural_discovery([item("T")], "missing", ())
        with self.assertRaises(ValueError):
            run_structural_discovery([item("T")], "T", (), max_per_wave=0)


if __name__ == "__main__":
    unittest.main()
