import unittest

from imia.agent_runtime import MockProvider, Proposal, RunResult, run_research
from imia.review_gate import ReviewDecision, evaluate_run


class ReviewGateTests(unittest.TestCase):
    def setUp(self):
        self.run = RunResult((Proposal("hypothesis", "A claim", ("e1",)),), True)

    def test_default_proposed(self):
        result = evaluate_run(self.run, {"e1"})
        self.assertEqual(result.claims[0]["status"], "proposed")

    def test_explicit_review(self):
        review = ReviewDecision(0, "reviewer", "Checked source", ("e1",), True)
        result = evaluate_run(self.run, {"e1"}, (review,))
        self.assertEqual(result.claims[0]["status"], "supported")
        self.assertIn("supported", result.to_json())

    def test_rejection(self):
        review = ReviewDecision(0, "reviewer", "Insufficient evidence", (), False)
        self.assertEqual(evaluate_run(self.run, {"e1"}, (review,)).claims[0]["status"], "rejected")

    def test_no_unsupported_promotion(self):
        for refs in ((), ("unknown",), ("e2",)):
            with self.subTest(refs=refs), self.assertRaises(ValueError):
                evaluate_run(self.run, {"e1", "e2"}, (ReviewDecision(0, "r", "why", refs, True),))

    def test_duplicate_and_incomplete(self):
        review = ReviewDecision(0, "r", "why", ("e1",), True)
        with self.assertRaises(ValueError):
            evaluate_run(self.run, {"e1"}, (review, review))
        with self.assertRaises(ValueError):
            evaluate_run(RunResult(self.run.proposals, False), {"e1"}, (review,))

    def test_mock_run_stays_proposed(self):
        result = evaluate_run(run_research(MockProvider(), "Question"), set())
        self.assertTrue(all(c["status"] == "proposed" for c in result.claims))
