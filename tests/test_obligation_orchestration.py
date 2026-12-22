import unittest
from imia.proof_obligations import Obligation, State
from imia.lemma_review import Review
from imia.rh_ledger_evidence import SERIES_STATEMENT
from imia.unified_evidence_registry import SERIES_CHECK
from imia.obligation_orchestration import orchestrate


class OrchestrationTests(unittest.TestCase):
    def setUp(self):
        self.items = [Obligation("a", "rh", "Review bound", "a"*64),
                      Obligation("b", "rh", "Review extension", "a"*64,
                                 dependencies=("a",), state=State.REVIEW_REQUIRED)]
        self.candidate = Review("c", "rh", SERIES_STATEMENT, "root")
        self.manifest = {"check": SERIES_CHECK, "candidate_id": "c", "k": 2, "n": 5}
        self.assignments = {"a": ("c", self.manifest)}

    def test_replay_and_unresolved(self):
        report = orchestrate(self.items, [self.candidate], self.assignments)
        self.assertEqual(report["unresolved_count"], 2)
        self.assertTrue(report["results"][0]["replay"]["matches"])
        self.assertEqual(report["results"][1]["blocked_by"], ["a"])
        self.assertEqual(self.items[0].state, State.OPEN)
        self.assertEqual(report["results"][1]["disposition"], "NO_CHECK_ASSIGNED")

    def test_unknown_assignment(self):
        with self.assertRaises(ValueError):
            orchestrate(self.items, [self.candidate], {"missing": ("c", self.manifest)})

    def test_wrong_problem(self):
        other = Review("c", "other", SERIES_STATEMENT, "root")
        with self.assertRaises(ValueError):
            orchestrate(self.items, [other], self.assignments)

    def test_duplicate_candidate(self):
        with self.assertRaises(ValueError):
            orchestrate(self.items, [self.candidate, self.candidate], self.assignments)

    def test_invalid_dependency(self):
        self.items[0].dependencies = ("b",)
        with self.assertRaises(ValueError):
            orchestrate(self.items, [self.candidate], self.assignments)

    def test_wrong_identity(self):
        with self.assertRaises(ValueError):
            orchestrate(self.items, [self.candidate], {"a": ("c", dict(self.manifest, candidate_id="x"))})
