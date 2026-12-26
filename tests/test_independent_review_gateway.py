from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from imia.campaign_evidence_registry import CampaignEvidenceRegistry
from imia.evidence import EvidenceRecord
from imia.independent_review_gateway import IndependentReviewGateway, ReviewGatewayError
from imia.proof_registry import Claim, ProofRegistry


class IndependentReviewGatewayTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.proof = ProofRegistry(claims=[
            Claim("claim-rh", "The exact registered RH target statement", "UNDER_REVIEW",
                  evidence_ids=("ev-lean",))
        ])
        self.evidence = CampaignEvidenceRegistry(self.proof)
        self.evidence.register_evidence(EvidenceRecord.now(
            evidence_id="ev-lean", source_id="rh-campaign", locator="https://example.invalid/lean",
            evidence_type="formalization", method="pinned_artifact_ingestion",
            description="Lean source artifact"
        ))
        self.gateway = IndependentReviewGateway(
            Path(self.temp.name) / "irrl.sqlite", self.proof, self.evidence
        )
        self.invitation = self.gateway.create_invitation(
            invitation_id="invite-1", campaign_id="riemann-hypothesis",
            claim_id="claim-rh", dossier_revision=3, dossier_digest="a" * 64,
            evidence_ids=("ev-lean",), authors=("author-1",),
            scope=("analytic_number_theory", "formal_methods")
        )

    def reviewer(self, reviewer_id="reviewer-1", conflict="DECLARED_NONE",
                 expertise=("analytic_number_theory",)):
        return self.gateway.register_reviewer(
            reviewer_id=reviewer_id, expertise=expertise,
            identity_assurance="SELF_ATTESTED", conflict_declaration=conflict,
            conflict_details=("financial relationship",) if conflict == "DECLARED_CONFLICT" else ()
        )

    def test_conflicted_reviewer_cannot_be_assigned(self):
        self.reviewer(conflict="DECLARED_CONFLICT")
        with self.assertRaisesRegex(ReviewGatewayError, "declared a conflict"):
            self.gateway.assign(review_id="r-1", invitation_id="invite-1", reviewer_id="reviewer-1")

    def test_author_cannot_review_own_dossier(self):
        self.gateway.register_reviewer(
            reviewer_id="author-1", expertise=("formal_methods",),
            identity_assurance="SELF_ATTESTED", conflict_declaration="DECLARED_NONE"
        )
        with self.assertRaisesRegex(ReviewGatewayError, "own dossier"):
            self.gateway.assign(review_id="r-1", invitation_id="invite-1", reviewer_id="author-1")

    def test_stale_dossier_revision_is_rejected(self):
        self.reviewer()
        self.gateway.assign(review_id="r-1", invitation_id="invite-1", reviewer_id="reviewer-1")
        with self.assertRaisesRegex(ReviewGatewayError, "stale dossier"):
            self.gateway.submit_report(
                report_id="report-1", review_id="r-1", reviewer_id="reviewer-1",
                dossier_revision=2, dossier_digest="a" * 64,
                scope=("analytic_number_theory",), findings=(),
                build_outcome="REPRODUCED", experiment_outcome="NOT_RUN",
                mathematical_assessment="NOT_ASSESSED", conclusion="Build replay only.",
                limitations=("No mathematical proof assessment.",)
            )

    def test_report_links_evidence_without_promoting_claim(self):
        self.reviewer()
        self.gateway.assign(review_id="r-1", invitation_id="invite-1", reviewer_id="reviewer-1")
        result = self.gateway.submit_report(
            report_id="report-1", review_id="r-1", reviewer_id="reviewer-1",
            dossier_revision=3, dossier_digest="a" * 64,
            scope=("analytic_number_theory",),
            findings=({"finding_id": "f-1", "evidence_ids": ["ev-lean"],
                       "severity": "OBSERVATION", "statement": "Inspect dependency closure."},),
            build_outcome="REPRODUCED", experiment_outcome="NOT_RUN",
            mathematical_assessment="NOT_ASSESSED",
            conclusion="The pinned build was reproduced; no mathematical conclusion is made.",
            limitations=("Build replay is not theorem verification.",)
        )
        self.assertFalse(result["claim_status_changed"])
        self.assertEqual(result["claim_status"], "UNDER_REVIEW")
        self.assertIn(result["review_evidence_id"], self.proof.claims[0].evidence_ids)
        self.assertTrue(self.gateway.verify_event_chain()["valid"])
        self.assertEqual(self.gateway.get_report("report-1")["report_digest"], result["report_digest"])

    def test_audit_and_governance_accept_review_not_claim(self):
        self.reviewer()
        self.gateway.assign(review_id="r-1", invitation_id="invite-1", reviewer_id="reviewer-1")
        result = self.gateway.submit_report(
            report_id="report-1", review_id="r-1", reviewer_id="reviewer-1",
            dossier_revision=3, dossier_digest="a" * 64,
            scope=("analytic_number_theory",), findings=(),
            build_outcome="REPRODUCED", experiment_outcome="NOT_RUN",
            mathematical_assessment="NOT_ASSESSED",
            conclusion="Only the pinned build was reproduced.",
            limitations=("No mathematical proof assessment.",)
        )
        with self.assertRaisesRegex(ReviewGatewayError, "cannot independently audit"):
            self.gateway.record_independent_audit(
                audit_id="audit-self", review_id="r-1", auditor_id="reviewer-1",
                report_digest=result["report_digest"], outcome="COMPLETE",
                findings=("Check report provenance.",)
            )
        self.gateway.record_independent_audit(
            audit_id="audit-1", review_id="r-1", auditor_id="independent-auditor",
            report_digest=result["report_digest"], outcome="COMPLETE",
            findings=("Report provenance and scope checked.",)
        )
        decision = self.gateway.record_governance_decision(
            decision_id="decision-1", review_id="r-1",
            governance_actor="review-board", decision="ACCEPTED_AS_REVIEW",
            rationale="The review record passed independent audit."
        )
        self.assertEqual(decision["claim_promotion"], "NOT_PERMITTED")
        self.assertEqual(self.proof.claims[0].status, "UNDER_REVIEW")
        self.assertTrue(self.gateway.verify_event_chain()["valid"])

    def test_event_chain_detects_database_tampering(self):
        self.reviewer()
        with self.gateway._connect() as db:
            db.execute("DROP TRIGGER irrl_events_no_update")
            db.execute("UPDATE irrl_events SET payload_json='{}' WHERE event_type='REVIEWER_REGISTERED'")
        self.assertFalse(self.gateway.verify_event_chain()["valid"])


    def test_registry_link_failure_rolls_back_in_memory_mutations(self):
        self.reviewer()
        self.gateway.assign(review_id="r-rollback", invitation_id="invite-1", reviewer_id="reviewer-1")
        original_claims = list(self.proof.claims)
        original_validate = self.proof.validate
        self.proof.validate = lambda: ["forced validation failure"]
        with self.assertRaisesRegex(ReviewGatewayError, "forced validation failure"):
            self.gateway.submit_report(
                report_id="report-rollback", review_id="r-rollback", reviewer_id="reviewer-1",
                dossier_revision=3, dossier_digest="a" * 64,
                scope=("analytic_number_theory",), findings=(),
                build_outcome="NOT_RUN", experiment_outcome="NOT_RUN",
                mathematical_assessment="NOT_ASSESSED",
                conclusion="Failure-injection test.", limitations=("Test only.",)
            )
        self.proof.validate = original_validate
        self.assertEqual(self.proof.claims, original_claims)
        self.assertNotIn("irrl-review:report-rollback", self.evidence.evidence)
        # The durable report remains available for diagnosis/reconciliation.
        self.assertEqual(
            self.gateway.get_report("report-rollback")["report"]["report_id"],
            "report-rollback"
        )
        pending = self.gateway.evidence_outbox_status("report-rollback")
        self.assertEqual(pending["state"], "PENDING")
        self.assertEqual(pending["attempts"], 1)
        self.assertIn("forced validation failure", pending["last_error"])

        # Recovery retries the durable operation after the registry becomes healthy.
        result = self.gateway.reconcile_evidence_links(report_id="report-rollback")
        self.assertEqual(result["results"][0]["state"], "COMPLETE")
        self.assertEqual(
            self.gateway.evidence_outbox_status("report-rollback")["state"], "COMPLETE"
        )
        self.assertIn("irrl-review:report-rollback", self.proof.claims[0].evidence_ids)

    def test_outbox_reconciliation_is_idempotent_after_gateway_restart(self):
        self.reviewer()
        self.gateway.assign(review_id="r-restart", invitation_id="invite-1", reviewer_id="reviewer-1")
        self.gateway.submit_report(
            report_id="report-restart", review_id="r-restart", reviewer_id="reviewer-1",
            dossier_revision=3, dossier_digest="a" * 64,
            scope=("analytic_number_theory",), findings=(),
            build_outcome="NOT_RUN", experiment_outcome="NOT_RUN",
            mathematical_assessment="NOT_ASSESSED",
            conclusion="Restart recovery test.", limitations=("Test only.",)
        )
        restarted = IndependentReviewGateway(
            Path(self.temp.name) / "irrl.sqlite", self.proof, self.evidence
        )
        result = restarted.reconcile_evidence_links(report_id="report-restart")
        self.assertEqual(result["processed"], 0)
        self.assertEqual(
            restarted.evidence_outbox_status("report-restart")["state"], "COMPLETE"
        )
        self.assertEqual(
            self.proof.claims[0].evidence_ids.count("irrl-review:report-restart"), 1
        )


if __name__ == "__main__":
    unittest.main()
