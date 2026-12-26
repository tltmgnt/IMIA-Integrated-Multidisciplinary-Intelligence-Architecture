from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from imia.campaign_evidence_registry import CampaignEvidenceRegistry
from imia.evidence import EvidenceRecord
from imia.independent_review_gateway import IndependentReviewGateway
from imia.irrl_startup_recovery import IRRLStartupRecovery, StartupRecoveryError
from imia.proof_registry import Claim, ProofRegistry
from imia.registry_snapshot_store import PersistentRegistryAdapter


class IRRLStartupRecoveryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        root = Path(self.temp.name)
        self.proof = ProofRegistry(claims=[
            Claim("claim-rh", "Exact registered RH target", "UNDER_REVIEW",
                  evidence_ids=("ev-lean",))
        ])
        self.evidence = CampaignEvidenceRegistry(self.proof)
        self.evidence.register_evidence(EvidenceRecord.now(
            evidence_id="ev-lean", source_id="rh-campaign",
            locator="https://example.invalid/lean", evidence_type="formalization",
            method="pinned_ingestion", description="Pinned Lean artifact",
        ))
        self.gateway = IndependentReviewGateway(root / "gateway.sqlite", self.proof, self.evidence)
        self.snapshots = PersistentRegistryAdapter(root / "snapshots.sqlite", self.proof, self.evidence)
        self.recovery = IRRLStartupRecovery(self.snapshots, self.gateway)
        self.snapshots.save(expected_version=0)

    def create_pending_report(self):
        self.gateway.create_invitation(
            invitation_id="invite-1", campaign_id="riemann-hypothesis",
            claim_id="claim-rh", dossier_revision=1, dossier_digest="a" * 64,
            evidence_ids=("ev-lean",), authors=("author-1",),
            scope=("analytic_number_theory",),
        )
        self.gateway.register_reviewer(
            reviewer_id="reviewer-1", expertise=("analytic_number_theory",),
            identity_assurance="SELF_ATTESTED", conflict_declaration="DECLARED_NONE",
        )
        self.gateway.assign(
            review_id="review-1", invitation_id="invite-1", reviewer_id="reviewer-1"
        )
        reconcile = self.gateway.reconcile_evidence_links
        self.gateway.reconcile_evidence_links = lambda **kwargs: {
            "processed": 1, "results": [{"report_id": "report-1", "state": "PENDING"}]
        }
        try:
            self.gateway.submit_report(
                report_id="report-1", review_id="review-1", reviewer_id="reviewer-1",
                dossier_revision=1, dossier_digest="a" * 64,
                scope=("analytic_number_theory",), findings=(),
                build_outcome="NOT_RUN", experiment_outcome="NOT_RUN",
                mathematical_assessment="NOT_ASSESSED",
                conclusion="Review report recorded for startup recovery test.",
                limitations=("No mathematical proof assessment.",),
            )
        finally:
            self.gateway.reconcile_evidence_links = reconcile
        self.assertEqual(self.gateway.evidence_outbox_status("report-1")["state"], "PENDING")

    def test_restores_snapshot_replays_outbox_and_saves_reconciled_snapshot(self):
        self.create_pending_report()
        report = self.recovery.recover()
        self.assertEqual(report["status"], "RECOVERED")
        self.assertEqual(report["outbox"]["processed"], 1)
        self.assertEqual(self.gateway.evidence_outbox_status("report-1")["state"], "COMPLETE")
        self.assertIn("irrl-review:report-1", self.proof.claims[0].provenance)
        self.assertEqual(self.proof.claims[0].status, "UNDER_REVIEW")
        self.assertEqual(report["claim_status_changes"], 0)
        self.assertEqual(report["registry_snapshot_after_replay"]["version"], 2)
        self.assertEqual(self.recovery.get_report(report["recovery_id"])["report_digest"],
                         report["report_digest"])

    def test_missing_snapshot_fails_closed_and_records_report(self):
        self.snapshots = PersistentRegistryAdapter(
            Path(self.temp.name) / "empty.sqlite", self.proof, self.evidence
        )
        self.recovery = IRRLStartupRecovery(self.snapshots, self.gateway)
        original = list(self.proof.claims)
        with self.assertRaises(StartupRecoveryError) as caught:
            self.recovery.recover()
        self.assertEqual(caught.exception.report["status"], "FAILED")
        self.assertIn("no persisted registry snapshot", caught.exception.report["error"])
        self.assertEqual(self.proof.claims, original)

    def test_tampered_snapshot_fails_before_registry_mutation(self):
        with self.snapshots._connect() as db:
            db.execute("DROP TRIGGER irrl_registry_snapshots_no_update")
            db.execute("UPDATE irrl_registry_snapshots SET payload_json='{}' WHERE version=1")
        original = list(self.proof.claims)
        with self.assertRaises(StartupRecoveryError):
            self.recovery.recover()
        self.assertEqual(self.proof.claims, original)

    def test_corrupt_event_chain_fails_before_snapshot_restore(self):
        self.create_pending_report()
        original = list(self.proof.claims)
        with self.gateway._connect() as db:
            db.execute("DROP TRIGGER irrl_events_no_update")
            db.execute("UPDATE irrl_events SET payload_json='{}' WHERE event_type='REPORT_SUBMITTED'")
        with self.assertRaises(StartupRecoveryError) as caught:
            self.recovery.recover()
        self.assertIn("event journal integrity", caught.exception.report["error"])
        self.assertEqual(self.proof.claims, original)

    def test_reconciliation_failure_remains_pending_and_fails_closed(self):
        self.create_pending_report()
        original = self.gateway.reconcile_evidence_links
        self.gateway.reconcile_evidence_links = lambda **kwargs: {
            "processed": 1, "results": [{"report_id": "report-1", "state": "PENDING",
                                          "error": "injected failure"}]
        }
        try:
            with self.assertRaises(StartupRecoveryError) as caught:
                self.recovery.recover()
        finally:
            self.gateway.reconcile_evidence_links = original
        self.assertIn("remain pending", caught.exception.report["error"])
        self.assertEqual(caught.exception.report["status"], "FAILED")


if __name__ == "__main__":
    unittest.main()
