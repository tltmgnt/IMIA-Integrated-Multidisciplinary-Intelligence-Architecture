import unittest

from imia.proof_obligations import Obligation
from imia.lemma_candidates import (
    ObligationCandidateReport, ObligationLemmaCandidate,
)
from imia.proof_search_schedule import schedule_proof_search


def item(key, deps=()):
    return Obligation(key, "p", f"Statement {key}", "a" * 64, deps)


def candidate(key, parent="T", score=1.0, assumptions=(), impact=1):
    return ObligationLemmaCandidate(parent, key, f"Statement {key}",
                                    "a" * 64, tuple(assumptions), impact, score)


def report(*candidates, root="T", cycles=()):
    return ObligationCandidateReport(root, tuple(candidates), (), tuple(cycles),
                                     (), ())


class SchedulingTests(unittest.TestCase):
    def test_dependency_waves_and_priority(self):
        items = [item("T"), item("A"), item("B", ("A",)), item("C")]
        before = [(x.state, list(x.evidence)) for x in items]
        result = schedule_proof_search(
            items, report(candidate("A", score=2), candidate("B", score=10),
                          candidate("C", score=3)),
            max_attempts=3, max_per_wave=2,
            available_prerequisites=frozenset(),
        )
        self.assertEqual([(t.candidate_id, t.wave) for t in result.tasks],
                         [("C", 0), ("A", 0), ("B", 1)])
        self.assertEqual(result.status, "PLAN_ONLY")
        self.assertEqual(result.proof_validity, "NOT_VERIFIED")
        self.assertEqual(before, [(x.state, list(x.evidence)) for x in items])

    def test_missing_prerequisite_blocks_candidate(self):
        items = [item("T"), item("A", ("external",))]
        # Registry requires every dependency to exist.
        items = [item("T"), item("external"), item("A", ("external",))]
        result = schedule_proof_search(items, report(candidate("A")))
        self.assertEqual(result.tasks, ())
        self.assertEqual(result.blocked[0].candidate_id, "A")
        self.assertIn("MISSING_PREREQUISITE:external", result.blocked[0].reasons)

    def test_available_prerequisite_unblocks(self):
        items = [item("T"), item("external"), item("A", ("external",))]
        result = schedule_proof_search(
            items, report(candidate("A")),
            available_prerequisites=frozenset({"external"}),
        )
        self.assertEqual([t.candidate_id for t in result.tasks], ["A"])

    def test_assumptions_and_cycles_block(self):
        items = [item("T"), item("A")]
        r = report(candidate("A", assumptions=("H",)))
        blocked = schedule_proof_search(items, r)
        self.assertIn("UNAVAILABLE_ASSUMPTION:H", blocked.blocked[0].reasons)
        cyclic = schedule_proof_search(items, report(candidate("A"), cycles=(("T","A","T"),)),
                                       available_assumptions=frozenset({"H"}))
        self.assertIn("DECOMPOSITION_CYCLE", cyclic.blocked[0].reasons)

    def test_budget_and_validation(self):
        items = [item("T"), item("A"), item("B"), item("C")]
        result = schedule_proof_search(
            items, report(candidate("A", score=3), candidate("B", score=2),
                          candidate("C", score=1)), max_attempts=2,
        )
        self.assertEqual([t.candidate_id for t in result.tasks], ["A", "B"])
        self.assertEqual(result.deferred_by_budget, ("C",))
        with self.assertRaises(ValueError):
            schedule_proof_search(items, report(), max_attempts=-1)
        with self.assertRaises(ValueError):
            schedule_proof_search(items, report(), max_per_wave=0)


if __name__ == "__main__":
    unittest.main()
