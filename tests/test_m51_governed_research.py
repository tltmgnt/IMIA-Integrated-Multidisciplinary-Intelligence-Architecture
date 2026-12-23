import unittest
from m51_governed_research import Budget, Candidate, ResearchState

class ResearchTests(unittest.TestCase):
    def test_budget_resume(self):
        s = ResearchState()
        for name in ("a", "b"):
            s.enqueue(Candidate(name, "test", 2))
        evaluate = lambda c: {"status": "inconclusive", "evidence_ref": c.id}
        result = s.session(Budget(1, 2), evaluate)
        self.assertEqual(result["reason"], "budget_exhausted")
        restored = ResearchState.restore(s.checkpoint())
        self.assertEqual(restored.session(Budget(), evaluate)["reason"], "queue_empty")
        self.assertEqual(restored.completed, ["a", "b"])

    def test_no_evidence_no_support(self):
        s = ResearchState()
        s.enqueue(Candidate("a", "test", 1))
        s.session(Budget(), lambda c: {"status": "supported"})
        self.assertIn("error", s.events[0])
        self.assertNotIn("result", s.events[0])

    def test_no_proof_promotion(self):
        s = ResearchState()
        s.enqueue(Candidate("a", "test", 1))
        s.session(Budget(), lambda c: {"status": "proven", "evidence_ref": "x"})
        self.assertIn("error", s.events[0])

    def test_invalid_budget_and_duplicate(self):
        with self.assertRaises(ValueError):
            Budget(0, 1)
        s = ResearchState()
        s.enqueue(Candidate("a", "test", 1))
        with self.assertRaises(ValueError):
            s.enqueue(Candidate("a", "test", 1))

    def test_oversized_candidate_remains_pending(self):
        s = ResearchState()
        s.enqueue(Candidate("a", "test", 10))
        self.assertEqual(s.session(Budget(1, 1), lambda c: {})["pending"], 1)

if __name__ == "__main__":
    unittest.main()
