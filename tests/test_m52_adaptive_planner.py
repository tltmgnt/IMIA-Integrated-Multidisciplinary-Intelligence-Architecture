import unittest
from m52_adaptive_planner import Gap, propose, schedule
from m51_governed_research import ResearchState

class PlannerTests(unittest.TestCase):
    def gap(self, kind="scope"):
        return Gap("g1", "riemann-hypothesis", "Finite probe does not cover full claim", "dossier:1", kind)

    def test_alternatives_and_attempts(self):
        p = propose(self.gap())
        self.assertEqual(len(p), 2)
        self.assertEqual(len(propose(self.gap(), (p[0].method,))), 1)
        self.assertEqual(p[0].evidence_ref, "dossier:1")
        self.assertTrue(p[0].requires_review)

    def test_authorization(self):
        state = ResearchState()
        p = propose(self.gap())
        schedule(state, p, {p[0].method})
        self.assertEqual(len(state.pending), 1)
        self.assertEqual(state.pending[0].method, p[0].method)

    def test_invalid_gap(self):
        with self.assertRaises(ValueError):
            self.gap("unknown")
        with self.assertRaises(ValueError):
            Gap("g", "p", "claim", "", "scope")

    def test_counterexample_revision(self):
        self.assertIn("revise-hypothesis", [p.method for p in propose(self.gap("counterexample"))])

if __name__ == "__main__":
    unittest.main()
