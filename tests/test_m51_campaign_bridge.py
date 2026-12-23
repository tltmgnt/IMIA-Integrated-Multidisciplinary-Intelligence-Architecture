import unittest
from m51_campaign_bridge import new_state, evaluate, IDS
from m51_governed_research import Budget, ResearchState

class BridgeTests(unittest.TestCase):
    def test_six_campaigns_resume(self):
        state = new_state()
        first = state.session(Budget(2, 2), evaluate)
        self.assertEqual(first["pending"], 4)
        state = ResearchState.restore(state.checkpoint())
        state.session(Budget(10, 10), evaluate)
        self.assertEqual(set(state.completed), set(IDS))
        self.assertEqual(len(state.events), 6)
        for event in state.events:
            result = event["result"]
            self.assertFalse(result["solution_claim"])
            self.assertEqual(result["assurance"], "BLOCKED")
            self.assertEqual(result["formal_proof"], "NOT_RUN")
            self.assertIn("scope", result["observation"])
            self.assertTrue(result["evidence_ref"].startswith("sha256:"))

    def test_unknown_candidate_rejected(self):
        from m51_governed_research import Candidate
        with self.assertRaises(ValueError):
            evaluate(Candidate("unknown", "m50-probe", 1))

if __name__ == "__main__":
    unittest.main()
