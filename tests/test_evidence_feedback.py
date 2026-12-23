import unittest
from imia.adaptive_selection import Proposal
from imia.evidence_feedback import Trial, run
from imia.priority_feedback import update


class FeedbackTests(unittest.TestCase):
    def test_budget_and_blocked_assurance(self):
        trials = [Trial(Proposal("a", 1, 3, 1), "claim", "finite"),
                  Trial(Proposal("b", 1, 2, 1), "claim", "finite")]
        result = run(trials, 1, lambda c: {"scope": c.scope, "outcome": "SUPPORTED"})
        self.assertEqual(result["spent"], 1)
        self.assertEqual(result["results"][0]["outcome"], "SUPPORTED")
        self.assertEqual(result["results"][1]["outcome"], "BUDGET_STOP")
        self.assertEqual(result["assurance"], "BLOCKED")

    def test_scope_rejection(self):
        trial = Trial(Proposal("a", 1, 1, 1), "claim", "finite")
        result = run([trial], 1, lambda c: {"scope": "other", "outcome": "SUPPORTED"})
        self.assertEqual(result["results"][0]["outcome"], "SCOPE_REJECTED")

    def test_update(self):
        p = Proposal("a", 1, 10, 1)
        self.assertEqual(update(p, "REFUTED").information_gain, 5)
        self.assertEqual(p.information_gain, 10)
        with self.assertRaises(ValueError):
            update(p, "VERIFIED")


if __name__ == "__main__":
    unittest.main()
