import hashlib
import unittest

from imia.autonomous_scientific_theory_revision import AutonomousScientificTheoryRevision
from imia.autonomous_scientific_theory_competition import AutonomousScientificTheoryCompetition
from imia.autonomous_experimental_result_verification import AutonomousExperimentalResultVerification
from imia.autonomous_cross_experiment_evidence_synthesis import (
    AutonomousCrossExperimentEvidenceSynthesis, EvidenceSynthesisError
)

NOW = "2026-12-22T12:00:00Z"
PROTO = hashlib.sha256(b"protocol").hexdigest()


class M46Tests(unittest.TestCase):
    def setUp(self):
        self.m43 = AutonomousScientificTheoryRevision()
        self.m44 = AutonomousScientificTheoryCompetition()
        self.m45 = AutonomousExperimentalResultVerification()
        self.m46 = AutonomousCrossExperimentEvidenceSynthesis()
        self.m43.register_evidence({"schema":"imia.verified-evidence/1.0","evidence_id":"ev",
            "source_ref":"paper","provenance":"fixture","observed_at":NOW,"recorded_at":NOW,
            "verification_status":"VERIFIED","supports_claim_ids":["c"]})
        self.m43.register_theory({"schema":"imia.scientific-theory/1.0","theory_id":"T",
            "revision":"v1","name":"Theory","description":"fixture","created_at":NOW,
            "explanatory_claim_ids":["c"],"assumptions":[]})
        evaluation=self.m43.record_evaluation(theory_id="T",revision="v1",evidence_ids=["ev"],
            explanatory_coverage={"c":True},unresolved_conflict_ids=[],limitations=[],
            evaluator="reviewer",evaluated_at=NOW,assessment_basis="fixture")
        self.pred=self.m44.register_prediction(m43_engine=self.m43,theory_id="T",revision="v1",
            source_evaluation_id=evaluation["evaluation_id"],prediction_id="p",observable="temperature",
            conditions="fixed pressure",method="calorimetry",predicted_outcomes=["cold","warm"],
            falsification_criterion="outside set",assumptions=[],provenance="fixture",predicted_at=NOW)
        self.studies=[]
        for i, observed in enumerate(("cold","cold"),1):
            plan=self.m44.design_discriminating_experiment(prediction_ids=["p","p2"] if False else
                self._predictions_for_plan(i),experiment_id=f"x{i}",question="Measure temperature",
                protocol="protocol",controls=["control"],measurable_endpoint="temperature",
                safety_constraints=["lab approval"],design_rationale="replicate design",
                designer="designer",designed_at=NOW)
            outcome=self.m44.record_observed_outcome(experiment_id=f"x{i}",outcome_id=f"o{i}",
                observed_outcome=observed,evidence_refs=[{"evidence_id":f"e{i}",
                "evidence_digest":hashlib.sha256(f"e{i}".encode()).hexdigest(),
                "verification_status":"VERIFIED","source_ref":f"lab://{i}"}],
                deviations=[],observer=f"observer-{i}",observed_at=NOW,
                execution_record_ref=f"run://{i}",verification_status="VERIFIED")
            rep=self.m45.register_replication(m44_engine=self.m44,experiment_id=f"x{i}",outcome_id=f"o{i}",
                expected_outcome_digest=outcome["digest"],replication_id=f"r{i}",replicator_id=f"replicator-{i}",
                organization=f"lab-{i}",protocol_digest=PROTO,method="calorimetry",
                conditions="fixed pressure",observed_outcome=observed,
                evidence_refs=[{"evidence_id":f"re{i}","evidence_digest":hashlib.sha256(f"re{i}".encode()).hexdigest(),
                    "verification_status":"VERIFIED","source_ref":f"replica://{i}"}],
                deviations=[],performed_at=NOW,execution_record_ref=f"replica-run://{i}",
                independence_attestation="independent",verification_status="VERIFIED")
            self.studies.append({"m44_engine":self.m44,"experiment_id":f"x{i}","outcome_id":f"o{i}",
                                 "m45_engine":self.m45,"replication_ids":[f"r{i}"]})

    def _predictions_for_plan(self, i):
        # A second theory prediction is needed by M44's experiment planner.
        if not hasattr(self,"second_prediction"):
            self.m43.register_theory({"schema":"imia.scientific-theory/1.0","theory_id":"T2",
                "revision":"v1","name":"Theory 2","description":"fixture","created_at":NOW,
                "explanatory_claim_ids":["c"],"assumptions":[]})
            e=self.m43.record_evaluation(theory_id="T2",revision="v1",evidence_ids=["ev"],
                explanatory_coverage={"c":True},unresolved_conflict_ids=[],limitations=[],
                evaluator="reviewer",evaluated_at=NOW,assessment_basis="fixture")
            self.second_prediction=self.m44.register_prediction(m43_engine=self.m43,theory_id="T2",
                revision="v1",source_evaluation_id=e["evaluation_id"],prediction_id="p2",
                observable="temperature",conditions="fixed pressure",method="calorimetry",
                predicted_outcomes=["cold","warm"],falsification_criterion="outside set",
                assumptions=[],provenance="fixture",predicted_at=NOW)
        return ["p","p2"]

    def tearDown(self):
        self.m46.close(); self.m45.close(); self.m44.close(); self.m43.close()

    def synth(self, studies=None, sid="s1"):
        return self.m46.synthesize(studies=self.studies if studies is None else studies,
            synthesis_id=sid,question="Are outcomes consistent?",synthesis_method="descriptive exact-label aggregation",
            inclusion_rationale="Comparable observable and conditions.",
            exclusions=[],analyst="analyst",synthesized_at=NOW)

    def test_synthesizes_two_distinct_experiments(self):
        r=self.synth()
        self.assertEqual(r["experiment_count"],2)
        self.assertEqual(r["observation_count"],4)

    def test_counts_exact_outcome_labels(self):
        r=self.synth()
        self.assertEqual(r["descriptive_outcome_counts"],{"cold":4})

    def test_same_outcomes_classified_consistent(self):
        self.assertEqual(self.synth()["consistency_assessment"],
                         "SAME_RECORDED_OUTCOME_ACROSS_INCLUDED_RECORDS")

    def test_distinct_outcomes_flag_heterogeneity(self):
        # Change second study to a distinct but valid recorded outcome by constructing another source set.
        self._add_different_study("hot")
        self.assertEqual(self.synth(self.studies + [self.extra])["consistency_assessment"],
                         "CROSS_EXPERIMENT_OUTCOME_HETEROGENEITY")

    def _add_different_study(self, outcome_value):
        plan=self.m44.design_discriminating_experiment(prediction_ids=["p","p2"],experiment_id="x3",
            question="Measure temperature",protocol="protocol",controls=["control"],
            measurable_endpoint="temperature",safety_constraints=["lab approval"],
            design_rationale="independent run",designer="designer",designed_at=NOW)
        out=self.m44.record_observed_outcome(experiment_id="x3",outcome_id="o3",
            observed_outcome=outcome_value,evidence_refs=[{"evidence_id":"e3",
            "evidence_digest":hashlib.sha256(b"e3").hexdigest(),"verification_status":"VERIFIED","source_ref":"lab"}],
            deviations=[],observer="observer-3",observed_at=NOW,execution_record_ref="run-3",
            verification_status="VERIFIED")
        self.m45.register_replication(m44_engine=self.m44,experiment_id="x3",outcome_id="o3",
            expected_outcome_digest=out["digest"],replication_id="r3",replicator_id="replicator-3",
            organization="lab-3",protocol_digest=PROTO,method="calorimetry",conditions="fixed pressure",
            observed_outcome=outcome_value,evidence_refs=[{"evidence_id":"re3",
            "evidence_digest":hashlib.sha256(b"re3").hexdigest(),"verification_status":"VERIFIED","source_ref":"replica"}],
            deviations=[],performed_at=NOW,execution_record_ref="replica-3",
            independence_attestation="independent",verification_status="VERIFIED")
        self.extra={"m44_engine":self.m44,"experiment_id":"x3","outcome_id":"o3",
                    "m45_engine":self.m45,"replication_ids":["r3"]}

    def test_requires_two_studies(self):
        with self.assertRaises(EvidenceSynthesisError): self.synth(self.studies[:1])

    def test_rejects_duplicate_experiment(self):
        with self.assertRaises(EvidenceSynthesisError): self.synth([self.studies[0],self.studies[0]])

    def test_requires_same_observable_and_conditions(self):
        exp=self.m44.get_experiment("x2")
        altered=dict(exp); altered["conditions"]="different"
        class Different:
            def get_experiment(self, _): return altered
            def get_outcome(self, _): return self.m44.get_outcome("o2")
        bad=dict(self.studies[1]); bad["m44_engine"]=Different()
        with self.assertRaises(EvidenceSynthesisError): self.synth([self.studies[0],bad])

    def test_rejects_unknown_outcome(self):
        bad=dict(self.studies[0]); bad["outcome_id"]="missing"
        with self.assertRaises(EvidenceSynthesisError): self.synth([bad,self.studies[1]])

    def test_rejects_unknown_replication(self):
        bad=dict(self.studies[0]); bad["replication_ids"]=["missing"]
        with self.assertRaises(EvidenceSynthesisError): self.synth([bad,self.studies[1]])

    def test_requires_replication(self):
        bad=dict(self.studies[0]); bad["replication_ids"]=[]
        with self.assertRaises(EvidenceSynthesisError): self.synth([bad,self.studies[1]])

    def test_rejects_duplicate_replication_ids(self):
        bad=dict(self.studies[0]); bad["replication_ids"]=["r1","r1"]
        with self.assertRaises(EvidenceSynthesisError): self.synth([bad,self.studies[1]])

    def test_replication_digest_linkage_required(self):
        bad=dict(self.studies[0]); bad["outcome_id"]="o2"
        with self.assertRaises(EvidenceSynthesisError): self.synth([bad,self.studies[1]])

    def test_optional_proposal_must_match_study(self):
        bad=dict(self.studies[0]); bad["proposal_id"]="not-real"
        with self.assertRaises(EvidenceSynthesisError): self.synth([bad,self.studies[1]])

    def test_optional_adjudication_requires_proposal(self):
        bad=dict(self.studies[0]); bad["adjudication_id"]="a1"
        with self.assertRaises(EvidenceSynthesisError): self.synth([bad,self.studies[1]])

    def test_records_source_digests(self):
        r=self.synth()
        self.assertTrue(all(len(x["experiment_digest"])==64 for x in r["studies"]))
        self.assertTrue(all(len(x["outcome_digest"])==64 for x in r["studies"]))

    def test_includes_replication_digests(self):
        r=self.synth()
        self.assertTrue(all(len(x["replications"][0]["digest"])==64 for x in r["studies"]))

    def test_preserves_per_study_agreement_counts(self):
        r=self.synth()
        self.assertEqual([x["clean_replication_agreements"] for x in r["studies"]],[1,1])

    def test_disputed_evidence_takes_priority(self):
        self.m44.design_discriminating_experiment(prediction_ids=["p","p2"],experiment_id="x3",
            question="Measure temperature",protocol="protocol",controls=["control"],
            measurable_endpoint="temperature",safety_constraints=["lab approval"],
            design_rationale="independent run",designer="designer",designed_at=NOW)
        out=self.m44.record_observed_outcome(experiment_id="x3",outcome_id="o3",
            observed_outcome="cold",evidence_refs=[{"evidence_id":"e3",
            "evidence_digest":hashlib.sha256(b"e3").hexdigest(),"verification_status":"DISPUTED","source_ref":"lab"}],
            deviations=[],observer="observer-3",observed_at=NOW,execution_record_ref="run-3",
            verification_status="DISPUTED")
        self.m45.register_replication(m44_engine=self.m44,experiment_id="x3",outcome_id="o3",
            expected_outcome_digest=out["digest"],replication_id="r3",replicator_id="replicator-3",
            organization="lab-3",protocol_digest=PROTO,method="calorimetry",conditions="fixed pressure",
            observed_outcome="cold",evidence_refs=[{"evidence_id":"re3",
            "evidence_digest":hashlib.sha256(b"re3").hexdigest(),"verification_status":"DISPUTED","source_ref":"replica"}],
            deviations=[],performed_at=NOW,execution_record_ref="replica-3",
            independence_attestation="independent",verification_status="DISPUTED")
        extra={"m44_engine":self.m44,"experiment_id":"x3","outcome_id":"o3",
               "m45_engine":self.m45,"replication_ids":["r3"]}
        result=self.synth(self.studies+[extra])
        self.assertEqual(result["consistency_assessment"],"DISPUTED_EVIDENCE_PRESENT")
        self.assertEqual(result["verification_status_counts"]["DISPUTED"],2)

    def test_synthesis_is_immutable_and_retrievable(self):
        r=self.synth()
        self.assertEqual(self.m46.get_synthesis("s1")["digest"],r["digest"])
        with self.assertRaises(EvidenceSynthesisError): self.synth(sid="s1")

    def test_event_ledger_verifies(self):
        self.synth()
        self.assertTrue(self.m46.verify_event_ledger()["valid"])

    def test_schema_and_non_proof_status(self):
        r=self.synth()
        self.assertEqual(r["schema"],"imia.cross-experiment-evidence-synthesis/1.0")
        self.assertEqual(r["synthesis_status"],"DESCRIPTIVE_SYNTHESIS_NOT_SCIENTIFIC_PROOF")

    def test_synthesis_does_not_offer_theory_mutation(self):
        self.assertFalse(hasattr(self.m46,"update_theory"))
        self.assertFalse(hasattr(self.m46,"update_claim"))

    def test_exclusions_are_recorded(self):
        r=self.m46.synthesize(studies=self.studies,synthesis_id="s-ex",
            question="q",synthesis_method="descriptive",inclusion_rationale="criteria",
            exclusions=["study with unmatched conditions"],analyst="a",synthesized_at=NOW)
        self.assertEqual(r["exclusions"],["study with unmatched conditions"])

if __name__ == "__main__":
    unittest.main()
