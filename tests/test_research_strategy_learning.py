import unittest
from datetime import datetime, timezone

from imia.research_strategy_learning import AutonomousResearchStrategyLearner, StrategyLearningError
from imia.research_portfolio_optimizer import DIMENSIONS


WEIGHTS = {d:1/len(DIMENSIONS) for d in DIMENSIONS}


def rows(n=12):
    result=[]
    for i in range(n):
        x=i/(n-1)
        scores={d:0.5 for d in DIMENSIONS}
        scores["impact"]=x
        predicted=0.5
        observed=min(1.0,max(0.0,0.25+0.5*x))
        result.append({"observation_id":"obs-"+str(i),"predicted_value":predicted,
            "observed_value":observed,"dimension_scores":scores,"domain":"math" if i%2 else "biology"})
    return result


class StrategyLearningTests(unittest.TestCase):
    def setUp(self):
        self.engine=AutonomousResearchStrategyLearner()

    def tearDown(self):
        self.engine.close()

    def test_bounded_normalized_proposal_and_deterministic_diagnostics(self):
        report=self.engine.learn(strategy_id="strategy-v1",observations=rows(),
            current_weights=WEIGHTS,now=datetime(2026,1,1,tzinfo=timezone.utc))
        self.assertEqual(sum(report["proposed_weights"].values()),1.0)
        for d in DIMENSIONS:
            self.assertLessEqual(abs(report["weight_deltas"][d]),0.05+1e-9)
        self.assertGreater(report["proposed_weights"]["impact"],WEIGHTS["impact"])
        self.assertEqual(report["decision"],"HUMAN_REVIEW_REQUIRED")
        self.assertFalse(report["controls"]["optimizer_weights_mutated"])

    def test_insufficient_history_preserves_weights(self):
        report=self.engine.learn(strategy_id="s",observations=rows(3),current_weights=WEIGHTS,
            minimum_observations=8)
        self.assertEqual(report["proposed_weights"],WEIGHTS)
        self.assertFalse(report["sample_sufficient"])

    def test_constant_dimension_is_ineligible(self):
        data=rows()
        for row in data:
            row["dimension_scores"]["novelty"]=0.5
        report=self.engine.learn(strategy_id="s",observations=data,current_weights=WEIGHTS)
        self.assertFalse(report["dimension_diagnostics"]["novelty"]["eligible"])

    def test_weight_validation(self):
        bad=dict(WEIGHTS); bad["impact"]=2
        with self.assertRaises(StrategyLearningError):
            self.engine.learn(strategy_id="s",observations=rows(),current_weights=bad)

    def test_duplicate_observation_rejected(self):
        data=rows(); data[1]["observation_id"]=data[0]["observation_id"]
        with self.assertRaises(StrategyLearningError):
            self.engine.learn(strategy_id="s",observations=data,current_weights=WEIGHTS)

    def test_review_is_explicit_and_does_not_adopt_weights(self):
        report=self.engine.learn(strategy_id="s",observations=rows(),current_weights=WEIGHTS)
        review=self.engine.record_review(report_id=report["report_id"],reviewer_id="reviewer-1",
            decision="APPROVE_FOR_EXTERNAL_ADOPTION",rationale="Reviewed outcome definition and sample.")
        self.assertEqual(review["decision"],"APPROVE_FOR_EXTERNAL_ADOPTION")
        self.assertFalse(review["controls"]["weights_adopted_here"])

    def test_unknown_report_cannot_be_reviewed(self):
        with self.assertRaises(StrategyLearningError):
            self.engine.record_review(report_id="missing",reviewer_id="r",decision="REJECT",rationale="No report.")

    def test_ledger_verifies_proposal_and_review(self):
        report=self.engine.learn(strategy_id="s",observations=rows(),current_weights=WEIGHTS)
        self.engine.record_review(report_id=report["report_id"],reviewer_id="r",
            decision="REQUEST_REVISION",rationale="Need more independent outcomes.")
        self.assertTrue(self.engine.verify_ledger()["valid"])
        self.assertEqual(self.engine.verify_ledger()["records_checked"],2)

    def test_invalid_nonfinite_input_rejected(self):
        data=rows(); data[0]["observed_value"]=float("nan")
        with self.assertRaises(StrategyLearningError):
            self.engine.learn(strategy_id="s",observations=data,current_weights=WEIGHTS)


if __name__=="__main__":
    unittest.main()
