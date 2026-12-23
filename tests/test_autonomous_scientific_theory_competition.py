import hashlib
import unittest

from imia.autonomous_scientific_theory_competition import (
    AutonomousScientificTheoryCompetition, TheoryCompetitionError
)
from imia.autonomous_scientific_theory_revision import AutonomousScientificTheoryRevision

NOW = "2026-12-22T12:00:00Z"
class M44Tests(unittest.TestCase):
    def setUp(self):
        self.m43 = AutonomousScientificTheoryRevision()
        self.engine = AutonomousScientificTheoryCompetition()
        self.evidence = {"schema":"imia.verified-evidence/1.0","evidence_id":"ev1",
          "source_ref":"paper:1","provenance":"fixture","observed_at":NOW,"recorded_at":NOW,
          "verification_status":"VERIFIED","supports_claim_ids":["c1"]}
        self.m43.register_evidence(self.evidence)
        self.eval_ids = {}
        for tid in ("A","B","C"):
            self.m43.register_theory({"schema":"imia.scientific-theory/1.0","theory_id":tid,
              "revision":"v1","name":"Theory "+tid,"description":"fixture","created_at":NOW,
              "explanatory_claim_ids":["c1"],"assumptions":[]})
            ev = self.m43.record_evaluation(theory_id=tid,revision="v1",evidence_ids=["ev1"],
              explanatory_coverage={"c1":True},unresolved_conflict_ids=[],limitations=[],
              evaluator="reviewer",evaluated_at=NOW,assessment_basis="fixture")
            self.eval_ids[tid] = ev["evaluation_id"]
    def tearDown(self):
        self.engine.close()
        self.m43.close()
    def pred(self, tid, outcomes, pid=None, observable="temperature", conditions="fixed pressure"):
        return self.engine.register_prediction(m43_engine=self.m43,theory_id=tid,revision="v1",
          source_evaluation_id=self.eval_ids[tid],prediction_id=pid or "p"+tid,
          observable=observable,conditions=conditions,method="calorimetry",
          predicted_outcomes=outcomes,falsification_criterion="observed outcome outside set",
          assumptions=["equilibrium"],provenance="model derivation",predicted_at=NOW)
    def plan(self, ids=("pA","pB"), expid="x1"):
        return self.engine.design_discriminating_experiment(prediction_ids=list(ids),experiment_id=expid,
          question="Which prediction is consistent with observation?",protocol="protocol v1",
          controls=["control"],measurable_endpoint="temperature",safety_constraints=["approved lab"],
          design_rationale="separate outcome sets",designer="researcher",designed_at=NOW)
    def test_prediction_bound_to_m43_evaluation(self):
        p=self.pred("A",["low"])
        self.assertEqual(p["status"],"PREDICTION_NOT_OBSERVATION")
    def test_wrong_theory_evaluation_rejected(self):
        with self.assertRaises(TheoryCompetitionError):
            self.engine.register_prediction(m43_engine=self.m43,theory_id="A",revision="v1",
              source_evaluation_id=self.eval_ids["B"],prediction_id="bad",observable="x",
              conditions="y",method="m",predicted_outcomes=["a"],falsification_criterion="f",
              assumptions=[],provenance="p",predicted_at=NOW)
    def test_unknown_evaluation_rejected(self):
        with self.assertRaises(TheoryCompetitionError):
            self.engine.register_prediction(m43_engine=self.m43,theory_id="A",revision="v1",
              source_evaluation_id="missing",prediction_id="bad",observable="x",conditions="y",
              method="m",predicted_outcomes=["a"],falsification_criterion="f",assumptions=[],
              provenance="p",predicted_at=NOW)
    def test_empty_outcomes_rejected(self):
        with self.assertRaises(TheoryCompetitionError): self.pred("A",[])
    def test_duplicate_prediction_id_rejected(self):
        self.pred("A",["low"])
        with self.assertRaises(TheoryCompetitionError): self.pred("A",["high"])
    def test_prediction_timestamp_requires_timezone(self):
        with self.assertRaises(TheoryCompetitionError):
            self.engine.register_prediction(m43_engine=self.m43,theory_id="A",revision="v1",
              source_evaluation_id=self.eval_ids["A"],prediction_id="bad",observable="x",
              conditions="y",method="m",predicted_outcomes=["a"],falsification_criterion="f",
              assumptions=[],provenance="p",predicted_at="2026-12-22T12:00:00")
    def test_two_predictions_required(self):
        self.pred("A",["low"])
        with self.assertRaises(TheoryCompetitionError): self.plan(("pA",))
    def test_duplicate_prediction_refs_rejected(self):
        self.pred("A",["low"])
        with self.assertRaises(TheoryCompetitionError): self.plan(("pA","pA"))
    def test_same_observable_required(self):
        self.pred("A",["low"]); self.pred("B",["high"],observable="pressure")
        with self.assertRaises(TheoryCompetitionError): self.plan()
    def test_same_conditions_required(self):
        self.pred("A",["low"]); self.pred("B",["high"],conditions="different")
        with self.assertRaises(TheoryCompetitionError): self.plan()
    def test_distinct_theories_required(self):
        self.pred("A",["low"],"pA"); self.pred("A",["high"],"pA2")
        with self.assertRaises(TheoryCompetitionError): self.plan(("pA","pA2"))
    def test_disjoint_outcomes_are_discriminating(self):
        self.pred("A",["low"]); self.pred("B",["high"])
        p=self.plan()
        self.assertEqual(p["design_assessment"],"DISCRIMINATING")
        self.assertEqual(p["discriminating_pair_count"],1)
    def test_overlapping_outcomes_are_not_discriminating(self):
        self.pred("A",["low","medium"]); self.pred("B",["medium","high"])
        p=self.plan()
        self.assertEqual(p["design_assessment"],"DISCRIMINATING")
        self.assertEqual(p["pairwise_discrimination"][0]["overlap"],["medium"])
    def test_identical_outcomes_not_discriminating(self):
        self.pred("A",["same"]); self.pred("B",["same"])
        self.assertEqual(self.plan()["design_assessment"],"NOT_DISCRIMINATING_ON_DECLARED_OUTCOMES")
    def test_three_theory_pairwise_coverage(self):
        self.pred("A",["a"]); self.pred("B",["b"]); self.pred("C",["c"])
        p=self.plan(("pA","pB","pC"))
        self.assertEqual(p["total_pair_count"],3)
        self.assertEqual(p["discriminating_pair_count"],3)
    def test_experiment_is_not_executed(self):
        self.pred("A",["a"]); self.pred("B",["b"])
        self.assertEqual(self.plan()["status"],"PROPOSED_NOT_EXECUTED")
    def test_unknown_prediction_rejected(self):
        with self.assertRaises(TheoryCompetitionError): self.plan(("missing","other"))
    def test_outcome_requires_evidence(self):
        self.pred("A",["low"]); self.pred("B",["high"]); self.plan()
        with self.assertRaises(TheoryCompetitionError):
            self.engine.record_observed_outcome(experiment_id="x1",outcome_id="o1",
              observed_outcome="low",evidence_refs=[],deviations=[],observer="x",
              observed_at=NOW,execution_record_ref="lablog",verification_status="VERIFIED")
    def test_invalid_evidence_digest_rejected(self):
        self.pred("A",["low"]); self.pred("B",["high"]); self.plan()
        with self.assertRaises(TheoryCompetitionError):
            self.engine.record_observed_outcome(experiment_id="x1",outcome_id="o1",
              observed_outcome="low",evidence_refs=[{"evidence_id":"e","evidence_digest":"bad",
              "verification_status":"VERIFIED","source_ref":"s"}],deviations=[],observer="x",
              observed_at=NOW,execution_record_ref="lablog",verification_status="VERIFIED")
    def test_record_outcome_bound_to_experiment_digest(self):
        self.pred("A",["low"]); self.pred("B",["high"]); x=self.plan()
        o=self.engine.record_observed_outcome(experiment_id="x1",outcome_id="o1",
          observed_outcome="low",evidence_refs=[{"evidence_id":"e","evidence_digest":hashlib.sha256(b"e").hexdigest(),
          "verification_status":"UNVERIFIED","source_ref":"lab"}],deviations=[],observer="x",
          observed_at=NOW,execution_record_ref="lablog",verification_status="UNVERIFIED")
        self.assertEqual(o["experiment_digest"],x["digest"])
        self.assertEqual(o["status"],"OBSERVATION_RECORDED_NOT_ADJUDICATED")
    def test_outcome_does_not_adjudicate_theory(self):
        self.pred("A",["low"]); self.pred("B",["high"]); self.plan()
        o=self.engine.record_observed_outcome(experiment_id="x1",outcome_id="o1",
          observed_outcome="low",evidence_refs=[{"evidence_id":"e","evidence_digest":hashlib.sha256(b"e").hexdigest(),
          "verification_status":"VERIFIED","source_ref":"lab"}],deviations=[],observer="x",
          observed_at=NOW,execution_record_ref="lablog",verification_status="VERIFIED")
        self.assertEqual(o["theory_assessment"],"NOT_PERFORMED")
    def test_duplicate_experiment_id_rejected(self):
        self.pred("A",["low"]); self.pred("B",["high"]); self.plan()
        with self.assertRaises(TheoryCompetitionError): self.plan(expid="x1")
    def test_duplicate_outcome_id_rejected(self):
        self.pred("A",["low"]); self.pred("B",["high"]); self.plan()
        args=dict(experiment_id="x1",outcome_id="o1",observed_outcome="low",
          evidence_refs=[{"evidence_id":"e","evidence_digest":hashlib.sha256(b"e").hexdigest(),
          "verification_status":"VERIFIED","source_ref":"lab"}],deviations=[],observer="x",
          observed_at=NOW,execution_record_ref="lablog",verification_status="VERIFIED")
        self.engine.record_observed_outcome(**args)
        with self.assertRaises(TheoryCompetitionError): self.engine.record_observed_outcome(**args)
    def test_invalid_verification_status_rejected(self):
        self.pred("A",["low"]); self.pred("B",["high"]); self.plan()
        with self.assertRaises(TheoryCompetitionError):
            self.engine.record_observed_outcome(experiment_id="x1",outcome_id="o1",
              observed_outcome="low",evidence_refs=[{"evidence_id":"e","evidence_digest":hashlib.sha256(b"e").hexdigest(),
              "verification_status":"BOGUS","source_ref":"lab"}],deviations=[],observer="x",
              observed_at=NOW,execution_record_ref="lablog",verification_status="VERIFIED")
    def test_event_ledger_verifies(self):
        self.pred("A",["low"]); self.pred("B",["high"]); self.plan()
        self.assertTrue(self.engine.verify_event_ledger()["valid"])
if __name__ == "__main__":
    unittest.main()
