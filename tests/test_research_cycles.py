import unittest
from imia.adaptive_selection import Proposal
from imia.evidence_feedback import Trial
from imia.research_cycles import cycles


class CycleTests(unittest.TestCase):
    def setUp(self):
        self.trial = Trial(Proposal("a", 1, 10, 1), "claim", "finite")

    def test_shared_budget(self):
        r = cycles([self.trial], 2, 5, lambda c: {
            "scope": c.scope, "outcome": "SUPPORTED"})
        self.assertEqual(len(r["history"]), 2)
        self.assertEqual(r["remaining"], 0)
        self.assertEqual(r["stop"], "BUDGET_EXHAUSTED")
        self.assertEqual(r["assurance"], "BLOCKED")
        self.assertAlmostEqual(r["proposals"][0].proposal.information_gain, 12.1)

    def test_no_work(self):
        r = cycles([], 3, 2, lambda c: None)
        self.assertEqual(r["stop"], "NO_ELIGIBLE_WORK")

    def test_cycle_limit(self):
        r = cycles([self.trial], 5, 1, lambda c: {
            "scope": c.scope, "outcome": "INCONCLUSIVE"})
        self.assertEqual(r["stop"], "CYCLE_LIMIT")
        self.assertEqual(r["remaining"], 4)

    def test_invalid_limits(self):
        with self.assertRaises(ValueError):
            cycles([], -1, 1, lambda c: None)
        with self.assertRaises(ValueError):
            cycles([], 1, 0, lambda c: None)


if __name__ == "__main__":
    unittest.main()
