import hashlib
import unittest

from imia.autonomous_scientific_theory_competition import AutonomousScientificTheoryCompetition
from imia.autonomous_scientific_theory_revision import AutonomousScientificTheoryRevision
from imia.autonomous_experimental_result_verification import (
    AutonomousExperimentalResultVerification, ExperimentalResultVerificationError
)

NOW = "2026-12-22T12:00:00Z"
SHA = hashlib.sha256(b"protocol").hexdigest()
EVIDENCE = [{"evidence_id":"rep-ev","evidence_digest":hashlib.sha256(b"rep-evidence").hexdigest(),
             "verification_status":"VERIFIED","source_ref":"lab://replication"}]


class M45Tests(unittest.TestCase):
    def setUp(self):
        self.m43 = AutonomousScientificTheoryRevision()
        self.m44 = AutonomousScientificTheoryCompetition()
        self.m45 = AutonomousExperimentalResultVerification()
        self.eval_ids = {}
        ev = {"schema":"imia.verified-evidence/1.0","evidence_id":"ev1","source_ref":"paper:1",
              "provenance":"fixture","observed_at":NOW,"recorded_at":NOW,
              "verification_status":"VERIFIED","supports_claim_ids":["c1"]}
        self.m43.register_evidence(ev)
        for tid in ("A","B"):
            self.m43.register_theory({"schema":"imia.scientific-theory/1.0","theory_id":tid,
                "revision":"v1","name":"Theory "+tid,"description":"fixture","created_at":NOW,
                "explanatory_claim_ids":["c1"],"assumptions":[]})
            result = self.m43.record_evaluation(theory_id=tid,revision="v1",evidence_ids=["ev1"],
                explanatory_coverage={"c1":True},unresolved_conflict_ids=[],limitations=[],
                evaluator="reviewer",evaluated_at=NOW,assessment_basis="fixture")
            self.eval_ids[tid] = result["evaluation_id"]
            self.m44.register_prediction(m43_engine=self.m43,theory_id=tid,revision="v1",
                source_evaluation_id=result["evaluation_id"],prediction_id="p"+tid,
                observable="temperature",conditions="fixed pressure",method="calorimetry",
                predicted_outcomes=["cold"] if tid=="A" else ["warm"],
                falsification_criterion="outside declared set",assumptions=["equilibrium"],
                provenance="fixture",predicted_at=NOW)
        self.plan = self.m44.design_discriminating_experiment(prediction_ids=["pA","pB"],
            experiment_id="x1",question="Which prediction fits?",protocol="protocol",
            controls=["control"],measurable_endpoint="temperature",safety_constraints=["lab approval"],
            design_rationale="different declared outcomes",designer="designer",designed_at=NOW)
        self.outcome = self.m44.record_observed_outcome(experiment_id="x1",outcome_id="o1",
            observed_outcome="cold",evidence_refs=[{"evidence_id":"original","evidence_digest":
            hashlib.sha256(b"original").hexdigest(),"verification_status":"VERIFIED","source_ref":"lab://original"}],
            deviations=[],observer="original-observer",observed_at=NOW,
            execution_record_ref="run://original",verification_status="VERIFIED")

    def tearDown(self):
        self.m45.close(); self.m44.close(); self.m43.close()

    def replication(self, rid="r1", replicator="replicator-1", outcome="cold", deviations=None,
                    status="VERIFIED", evidence=None):
        return self.m45.register_replication(m44_engine=self.m44,experiment_id="x1",outcome_id="o1",
            expected_outcome_digest=self.outcome["digest"],replication_id=rid,replicator_id=replicator,
            organization="Independent Lab",protocol_digest=SHA,method="calorimetry",
            conditions="fixed pressure",observed_outcome=outcome,evidence_refs=EVIDENCE if evidence is None else evidence,
            deviations=[] if deviations is None else deviations,performed_at=NOW,
            execution_record_ref="run://replica",independence_attestation="I declare independent execution",
            verification_status=status)

    def proposal(self, rid="r1"):
        return self.m45.propose_theory_adjudication(m44_engine=self.m44,experiment_id="x1",
            outcome_id="o1",replication_ids=[rid],proposal_id="proposal-1",
            rationale="Compare recorded outcomes with competing predictions.",
            proposed_by="analyst",proposed_at=NOW)

    def reviewers(self, digest, decision="RETAIN_PENDING_MORE_EVIDENCE"):
        return [{"reviewer_id":"rev-1","role":"scientist","qualifications":"PhD",
                 "rationale":"Reviewed source records.","conflict_declaration":"NONE_DECLARED",
                 "decision":decision,"proposal_digest":digest,"attested_at":NOW,"attestation":"attest-1"},
                {"reviewer_id":"rev-2","role":"methodologist","qualifications":"PhD",
                 "rationale":"Reviewed replication.","conflict_declaration":"NONE_DECLARED",
                 "decision":decision,"proposal_digest":digest,"attested_at":NOW,"attestation":"attest-2"}]

    def authority(self, digest, decision="RETAIN_PENDING_MORE_EVIDENCE"):
        return {"authority_id":"authority-1","role":"adjudicator","rationale":"Authorized review.",
                "decision":decision,"proposal_digest":digest,"authorized_at":NOW,"attestation":"authority-attest"}

    def test_exact_match_is_replication_agreement(self):
        self.assertEqual(self.replication()["assessment"],"REPLICATION_AGREES")

    def test_mismatch_is_disagreement(self):
        self.assertEqual(self.replication(outcome="warm")["assessment"],"REPLICATION_DISAGREES")

    def test_replication_binds_original_digest(self):
        r=self.replication()
        self.assertEqual(r["original_outcome_digest"],self.outcome["digest"])

    def test_bad_expected_digest_rejected(self):
        with self.assertRaises(ExperimentalResultVerificationError):
            self.m45.register_replication(m44_engine=self.m44,experiment_id="x1",outcome_id="o1",
                expected_outcome_digest="0"*64,replication_id="bad",replicator_id="r",
                organization="lab",protocol_digest=SHA,method="m",conditions="c",observed_outcome="cold",
                evidence_refs=EVIDENCE,deviations=[],performed_at=NOW,execution_record_ref="run",
                independence_attestation="independent",verification_status="VERIFIED")

    def test_missing_source_rejected(self):
        with self.assertRaises(ExperimentalResultVerificationError):
            self.m45.register_replication(m44_engine=self.m44,experiment_id="missing",outcome_id="o1",
                expected_outcome_digest=self.outcome["digest"],replication_id="bad",replicator_id="r",
                organization="lab",protocol_digest=SHA,method="m",conditions="c",observed_outcome="cold",
                evidence_refs=EVIDENCE,deviations=[],performed_at=NOW,execution_record_ref="run",
                independence_attestation="independent",verification_status="VERIFIED")

    def test_original_observer_cannot_be_replicator(self):
        with self.assertRaises(ExperimentalResultVerificationError): self.replication(replicator="original-observer")

    def test_duplicate_replicator_rejected(self):
        self.replication()
        with self.assertRaises(ExperimentalResultVerificationError): self.replication("r2","replicator-1")

    def test_duplicate_replication_id_rejected(self):
        self.replication()
        with self.assertRaises(ExperimentalResultVerificationError): self.replication()

    def test_invalid_protocol_digest_rejected(self):
        with self.assertRaises(ExperimentalResultVerificationError):
            self.m45.register_replication(m44_engine=self.m44,experiment_id="x1",outcome_id="o1",
                expected_outcome_digest=self.outcome["digest"],replication_id="bad",replicator_id="r",
                organization="lab",protocol_digest="no",method="m",conditions="c",observed_outcome="cold",
                evidence_refs=EVIDENCE,deviations=[],performed_at=NOW,execution_record_ref="run",
                independence_attestation="independent",verification_status="VERIFIED")

    def test_evidence_required(self):
        with self.assertRaises(ExperimentalResultVerificationError): self.replication(evidence=[])

    def test_invalid_evidence_digest_rejected(self):
        bad=[{"evidence_id":"e","evidence_digest":"bad","verification_status":"VERIFIED","source_ref":"s"}]
        with self.assertRaises(ExperimentalResultVerificationError): self.replication(evidence=bad)

    def test_unverified_evidence_does_not_count_as_agreement(self):
        self.assertEqual(self.replication(status="UNVERIFIED")["assessment"],"REPLICATION_UNVERIFIED")

    def test_disputed_evidence_is_flagged(self):
        ev=[dict(EVIDENCE[0],verification_status="DISPUTED")]
        self.assertEqual(self.replication(evidence=ev)["assessment"],"REPLICATION_DISPUTED")

    def test_replication_deviation_requires_review(self):
        self.assertEqual(self.replication(deviations=["temperature sensor changed"])["assessment"],
                         "DEVIATION_REVIEW_REQUIRED")

    def test_proposal_requires_replication(self):
        with self.assertRaises(ExperimentalResultVerificationError):
            self.m45.propose_theory_adjudication(m44_engine=self.m44,experiment_id="x1",
                outcome_id="o1",replication_ids=[],proposal_id="p",rationale="r",proposed_by="a",proposed_at=NOW)

    def test_proposal_contains_competing_theory_assessments(self):
        self.replication(); p=self.proposal()
        self.assertEqual(len(p["theory_assessments"]),2)
        self.assertEqual(p["theory_assessments"][0]["assessment"],"PREDICTIVE_COMPATIBILITY_ON_RECORDED_OUTCOMES")

    def test_prediction_mismatch_is_flag_not_rejection(self):
        self.replication(outcome="warm"); p=self.proposal()
        self.assertTrue(any(x["assessment"]=="PREDICTION_MISMATCH_REQUIRES_REVIEW"
                            for x in p["theory_assessments"]))

    def test_deviation_lowers_evidence_gate(self):
        self.replication(deviations=["changed method"]); p=self.proposal()
        self.assertEqual(p["evidence_gate"],"REVIEW_LIMITED_UNVERIFIED_OR_DEVIATING_EVIDENCE")

    def test_proposal_requires_correct_experiment_and_outcome(self):
        self.replication()
        with self.assertRaises(ExperimentalResultVerificationError):
            self.m45.propose_theory_adjudication(m44_engine=self.m44,experiment_id="x1",
                outcome_id="o1",replication_ids=["missing"],proposal_id="bad",rationale="r",
                proposed_by="a",proposed_at=NOW)

    def test_two_reviewers_and_separate_authority_can_adjudicate(self):
        self.replication(); p=self.proposal()
        a=self.m45.adjudicate(proposal_id="proposal-1",expected_proposal_digest=p["digest"],
            adjudication_id="a1",decision="RETAIN_PENDING_MORE_EVIDENCE",
            reviewers=self.reviewers(p["digest"]),authority=self.authority(p["digest"]),
            rationale="Human review recorded.",adjudicated_at=NOW)
        self.assertEqual(a["status"],"HUMAN_ADJUDICATION_RECORDED_NO_UPSTREAM_MUTATION")

    def test_one_reviewer_rejected(self):
        self.replication(); p=self.proposal()
        with self.assertRaises(ExperimentalResultVerificationError):
            self.m45.adjudicate(proposal_id="proposal-1",expected_proposal_digest=p["digest"],
                adjudication_id="a",decision="RETAIN_PENDING_MORE_EVIDENCE",reviewers=self.reviewers(p["digest"])[:1],
                authority=self.authority(p["digest"]),rationale="r",adjudicated_at=NOW)

    def test_duplicate_reviewers_rejected(self):
        self.replication(); p=self.proposal(); rs=self.reviewers(p["digest"]); rs[1]["reviewer_id"]="rev-1"
        with self.assertRaises(ExperimentalResultVerificationError):
            self.m45.adjudicate(proposal_id="proposal-1",expected_proposal_digest=p["digest"],
                adjudication_id="a",decision="RETAIN_PENDING_MORE_EVIDENCE",reviewers=rs,
                authority=self.authority(p["digest"]),rationale="r",adjudicated_at=NOW)

    def test_reviewer_disagreement_rejected(self):
        self.replication(); p=self.proposal(); rs=self.reviewers(p["digest"]); rs[1]["decision"]="REVISE_THEORY"
        with self.assertRaises(ExperimentalResultVerificationError):
            self.m45.adjudicate(proposal_id="proposal-1",expected_proposal_digest=p["digest"],
                adjudication_id="a",decision="RETAIN_PENDING_MORE_EVIDENCE",reviewers=rs,
                authority=self.authority(p["digest"]),rationale="r",adjudicated_at=NOW)

    def test_stale_proposal_digest_rejected(self):
        self.replication(); p=self.proposal()
        with self.assertRaises(ExperimentalResultVerificationError):
            self.m45.adjudicate(proposal_id="proposal-1",expected_proposal_digest="0"*64,
                adjudication_id="a",decision="RETAIN_PENDING_MORE_EVIDENCE",
                reviewers=self.reviewers(p["digest"]),authority=self.authority(p["digest"]),
                rationale="r",adjudicated_at=NOW)

    def test_authority_cannot_be_reviewer(self):
        self.replication(); p=self.proposal()
        with self.assertRaises(ExperimentalResultVerificationError):
            self.m45.adjudicate(proposal_id="proposal-1",expected_proposal_digest=p["digest"],
                adjudication_id="a",decision="RETAIN_PENDING_MORE_EVIDENCE",
                reviewers=self.reviewers(p["digest"]),authority=dict(self.authority(p["digest"]),authority_id="rev-1"),
                rationale="r",adjudicated_at=NOW)

    def test_authority_must_agree(self):
        self.replication(); p=self.proposal()
        with self.assertRaises(ExperimentalResultVerificationError):
            self.m45.adjudicate(proposal_id="proposal-1",expected_proposal_digest=p["digest"],
                adjudication_id="a",decision="RETAIN_PENDING_MORE_EVIDENCE",
                reviewers=self.reviewers(p["digest"]),authority=self.authority(p["digest"],"REVISE_THEORY"),
                rationale="r",adjudicated_at=NOW)

    def test_conflict_declaration_required(self):
        self.replication(); p=self.proposal(); rs=self.reviewers(p["digest"]); rs[0]["conflict_declaration"]=""
        with self.assertRaises(ExperimentalResultVerificationError):
            self.m45.adjudicate(proposal_id="proposal-1",expected_proposal_digest=p["digest"],
                adjudication_id="a",decision="RETAIN_PENDING_MORE_EVIDENCE",reviewers=rs,
                authority=self.authority(p["digest"]),rationale="r",adjudicated_at=NOW)

    def test_unsupported_decision_rejected(self):
        self.replication(); p=self.proposal()
        with self.assertRaises(ExperimentalResultVerificationError):
            self.m45.adjudicate(proposal_id="proposal-1",expected_proposal_digest=p["digest"],
                adjudication_id="a",decision="AUTO_ACCEPT",reviewers=self.reviewers(p["digest"]),
                authority=self.authority(p["digest"]),rationale="r",adjudicated_at=NOW)

    def test_event_ledger_integrity(self):
        self.replication(); self.proposal()
        self.assertTrue(self.m45.verify_event_ledger()["valid"])

    def test_no_upstream_mutation_api_is_exposed(self):
        self.assertFalse(hasattr(self.m45,"update_theory"))
        self.assertFalse(hasattr(self.m45,"update_claim"))
        self.assertFalse(hasattr(self.m45,"transition_tectx"))

if __name__ == "__main__":
    unittest.main()
