import unittest
from imia.autonomous_scientific_experimental_discrimination import (
    AutonomousScientificExperimentalDiscrimination, ExperimentalDiscriminationError
)
NOW="2026-12-22T12:00:00Z"

def prediction(pid="P1",tid="T1",probs=None):
    return {"schema":"imia.theory-prediction/1.0","prediction_id":pid,"theory_id":tid,
      "theory_revision":"1","theory_digest":"a"*64,"target_variable":"outcome",
      "outcome_space":["A","B"],"probabilities":probs or {"A":0.8,"B":0.2},
      "prediction_basis":"derived from stated model equations","assumptions":["stable conditions"],
      "issued_at":NOW}

def protocol(pid="X1",preds=None):
    return {"schema":"imia.experiment-protocol/1.0","protocol_id":pid,
      "title":"Discriminating test","hypothesis":"Competing predictions differ",
      "method":"controlled observation","measurement_plan":"record categorical outcome",
      "analysis_plan":"compare observed outcome likelihood under frozen predictions",
      "deviation_policy":"record every deviation before interpretation",
      "preregistered_by":"researcher","preregistered_at":NOW,
      "prediction_ids":preds or ["P1","P2"]}

class ExperimentalDiscriminationTests(unittest.TestCase):
    def setUp(self):
        self.engine=AutonomousScientificExperimentalDiscrimination()
        self.engine.register_prediction(prediction())
        self.engine.register_prediction(prediction("P2","T2",{"A":0.1,"B":0.9}))
    def tearDown(self): self.engine.close()
    def register_protocol(self):
        return self.engine.preregister_protocol(protocol())
    def observe(self, deviations=None):
        self.register_protocol()
        return self.engine.record_observation(protocol_id="X1",observed_outcome="A",
          observed_at=NOW,recorded_at=NOW,observer="observer",
          measurement_ref="dataset:trial-001",provenance="instrument log and lab record",
          deviations=deviations)
    def test_register_prediction(self):
        self.assertTrue(self.engine.register_prediction(prediction("P3"))["registered"])
    def test_prediction_identity_immutable(self):
        with self.assertRaises(ExperimentalDiscriminationError):
            self.engine.register_prediction(prediction("P1","T1",{"A":0.4,"B":0.6}))
    def test_invalid_prediction_schema(self):
        with self.assertRaises(ExperimentalDiscriminationError):
            self.engine.register_prediction({})
    def test_probability_sum_required(self):
        with self.assertRaises(ExperimentalDiscriminationError):
            self.engine.register_prediction(prediction("PX","TX",{"A":0.4,"B":0.4}))
    def test_probability_range_required(self):
        with self.assertRaises(ExperimentalDiscriminationError):
            self.engine.register_prediction(prediction("PX","TX",{"A":1.2,"B":-0.2}))
    def test_unique_outcomes_required(self):
        p=prediction("PX"); p["outcome_space"]=["A","A"]
        with self.assertRaises(ExperimentalDiscriminationError): self.engine.register_prediction(p)
    def test_protocol_requires_two_predictions(self):
        with self.assertRaises(ExperimentalDiscriminationError):
            self.engine.preregister_protocol(protocol(preds=["P1"]))
    def test_protocol_requires_known_predictions(self):
        with self.assertRaises(ExperimentalDiscriminationError):
            self.engine.preregister_protocol(protocol(preds=["P1","missing"]))
    def test_protocol_requires_shared_outcome_space(self):
        self.engine.register_prediction({**prediction("P3"),"outcome_space":["C","D"],
          "probabilities":{"C":0.5,"D":0.5}})
        with self.assertRaises(ExperimentalDiscriminationError):
            self.engine.preregister_protocol(protocol(preds=["P1","P3"]))
    def test_protocol_freezes_prediction_digests(self):
        result=self.register_protocol()
        self.assertEqual(result["status"],"PREREGISTERED_FROZEN")
        self.assertEqual(len(self.engine._get("protocols","protocol_id","X1")[0]["prediction_snapshots"]),2)
    def test_protocol_immutable(self):
        self.register_protocol()
        with self.assertRaises(ExperimentalDiscriminationError):
            self.engine.preregister_protocol({**protocol(),"title":"altered"})
    def test_observation_requires_known_protocol(self):
        with self.assertRaises(ExperimentalDiscriminationError):
            self.engine.record_observation(protocol_id="missing",observed_outcome="A",
              observed_at=NOW,recorded_at=NOW,observer="x",measurement_ref="x",provenance="x")
    def test_observation_outcome_must_be_in_protocol(self):
        self.register_protocol()
        with self.assertRaises(ExperimentalDiscriminationError):
            self.engine.record_observation(protocol_id="X1",observed_outcome="C",
              observed_at=NOW,recorded_at=NOW,observer="x",measurement_ref="x",provenance="x")
    def test_observation_captures_protocol_digest(self):
        o=self.observe()
        self.assertTrue(o["protocol_digest"])
    def test_deviations_are_preserved(self):
        o=self.observe(["temperature exceeded target"])
        self.assertEqual(o["deviations"],["temperature exceeded target"])
    def test_analysis_is_descriptive_not_selection(self):
        o=self.observe()
        a=self.engine.analyze_observation(o["observation_id"])
        self.assertEqual(a["selection"],"NO_AUTOMATIC_THEORY_SELECTION")
        self.assertEqual(len(a["prediction_assessments"]),2)
    def test_zero_probability_flags_model_data_tension(self):
        self.engine.register_prediction(prediction("P3","T3",{"A":0.0,"B":1.0}))
        self.engine.preregister_protocol(protocol(preds=["P1","P3"]))
        o=self.engine.record_observation(protocol_id="X1",observed_outcome="A",
          observed_at=NOW,recorded_at=NOW,observer="observer",measurement_ref="trial",
          provenance="raw measurement")
        a=self.engine.analyze_observation(o["observation_id"])
        self.assertTrue(a["prediction_assessments"][1]["zero_probability_observation"])
    def test_design_separation(self):
        r=self.engine.rank_experiment_discrimination(["P1","P2"])
        self.assertAlmostEqual(r["minimum_pairwise_separation"],0.7)
        self.assertIn("NO_AUTOMATIC_EXPERIMENT_SELECTION",r["selection"])
    def test_design_requires_two_distinct_predictions(self):
        with self.assertRaises(ExperimentalDiscriminationError):
            self.engine.rank_experiment_discrimination(["P1","P1"])
    def test_append_only_ledger_verifies(self):
        self.observe()
        self.assertTrue(self.engine.verify_event_ledger()["valid"])

if __name__=="__main__": unittest.main()
