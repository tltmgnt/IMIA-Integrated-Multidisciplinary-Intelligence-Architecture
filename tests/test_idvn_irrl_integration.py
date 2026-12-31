from __future__ import annotations

import base64
import tempfile
import unittest
from pathlib import Path

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from imia.campaign_evidence_registry import CampaignEvidenceRegistry
from imia.domain_model import VERIFICATION_SCHEMA
from imia.evidence import EvidenceRecord
from imia.idvn_irrl_integration import (
    assess_discovery_network_with_irrl,
    assess_discovery_network_with_trusted_authorities,
    validate_external_reproduction_binding,
    validate_signed_implementation_receipt,
)
from imia.independent_reproduction import INDEPENDENT_REPRODUCTION_PACKET_SCHEMA
from imia.independent_review_gateway import IndependentReviewGateway
from imia.independent_verifier_receipt import canonical_receipt_bytes
from imia.proof_registry import Claim, ProofRegistry
from imia.signed_verification import sign_verification_receipt


class IDVNIRRLIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.proof = ProofRegistry(claims=[
            Claim("claim-idvn", "Frozen bounded claim P over domain D", "UNDER_REVIEW",
                  evidence_ids=("evidence-1", "external-evidence-1"))
        ])
        self.evidence_registry = CampaignEvidenceRegistry(self.proof)
        self.evidence_registry.register_evidence(EvidenceRecord.now(
            evidence_id="evidence-1", source_id="idvn-campaign",
            locator="https://example.invalid/evidence-1",
            evidence_type="independent_implementation",
            method="separate_implementation",
            description="Independent implementation output"
        ))
        self.evidence_registry.register_evidence(EvidenceRecord.now(
            evidence_id="external-evidence-1", source_id="external-idvn-campaign",
            locator="https://example.invalid/external-evidence-1",
            evidence_type="external_reproduction",
            method="verifier_controlled_reproduction",
            description="External reproduction output"
        ))
        self.gateway = IndependentReviewGateway(
            Path(self.temp.name) / "irrl.sqlite", self.proof, self.evidence_registry
        )
        self.dossier_digest = "b" * 64
        self.gateway.create_invitation(
            invitation_id="invite-idvn", campaign_id="idvn-campaign",
            claim_id="claim-idvn", dossier_revision=1,
            dossier_digest=self.dossier_digest,
            evidence_ids=("evidence-1", "external-evidence-1"), authors=("origin-actor",),
            scope=("independent_implementation", "external_reproduction")
        )
        self.gateway.register_reviewer(
            reviewer_id="irrl-reviewer", expertise=("independent_implementation", "external_reproduction"),
            identity_assurance="SELF_ATTESTED", conflict_declaration="DECLARED_NONE"
        )
        self.gateway.assign(
            review_id="review-idvn", invitation_id="invite-idvn",
            reviewer_id="irrl-reviewer"
        )
        report = self.gateway.submit_report(
            report_id="report-idvn", review_id="review-idvn",
            reviewer_id="irrl-reviewer", dossier_revision=1,
            dossier_digest=self.dossier_digest,
            scope=("independent_implementation", "external_reproduction"),
            findings=({
                "finding_id": "finding-1",
                "evidence_ids": ["evidence-1", "external-evidence-1"],
                "severity": "OBSERVATION",
                "statement": "Reviewed independent implementation evidence.",
            },),
            build_outcome="REPRODUCED", experiment_outcome="NOT_RUN",
            mathematical_assessment="NOT_ASSESSED",
            conclusion="The implementation evidence was reviewed; no theorem claim is made.",
            limitations=("This is review of an artifact, not scientific claim acceptance.",)
        )
        self.report_digest = report["report_digest"]
        self.gateway.record_independent_audit(
            audit_id="audit-idvn", review_id="review-idvn",
            auditor_id="irrl-auditor", report_digest=self.report_digest,
            outcome="COMPLETE", findings=("Report digest and evidence references checked.",)
        )
        self.gateway.record_governance_decision(
            decision_id="decision-idvn", review_id="review-idvn",
            governance_actor="irrl-governance",
            decision="ACCEPTED_AS_REVIEW",
            rationale="The review record passed independent audit."
        )
        self.claim = {
            "claim_id": "claim-idvn",
            "statement": "Frozen bounded claim P over domain D",
            "source_sha256": "a" * 64,
            "origin": {
                "origin_actor_id": "origin-actor",
                "origin_organization_id": "origin-lab",
                "origin_implementation_id": "origin-impl",
                "origin_environment_id": "origin-env",
            },
        }
        self.receipt = {
            "schema": "imia.independent-discovery-network.v1",
            "evidence_id": "evidence-1", "claim_id": "claim-idvn",
            "lane": "independent_implementation",
            "actor_id": "independent-implementer",
            "organization_id": "independent-lab",
            "implementation_id": "independent-impl",
            "environment_id": "independent-env",
            "method_id": "independent-method",
            "scope": "Frozen bounded domain D.",
            "source_sha256": "a" * 64, "artifact_sha256": "c" * 64,
            "outcome": "MATCH", "executed_at": "2026-12-30T12:00:00Z",
            "conflict_reviewed": True, "conflict_found": False,
            "irrl_review_id": "review-idvn",
        }

    def assess(self, *, dossier_digest=None, evidence=None):
        return assess_discovery_network_with_irrl(
            self.claim, [evidence or self.receipt],
            required_lanes=["independent_implementation"],
            gateway=self.gateway,
            dossier_digest=dossier_digest or self.dossier_digest,
        )


    def external_reproduction_fixture(self):
        private_key = Ed25519PrivateKey.generate()
        private_raw = private_key.private_bytes(
            encoding=serialization.Encoding.Raw,
            format=serialization.PrivateFormat.Raw,
            encryption_algorithm=serialization.NoEncryption(),
        )
        public_raw = private_key.public_key().public_bytes(
            encoding=serialization.Encoding.Raw,
            format=serialization.PublicFormat.Raw,
        )
        evidence = {
            "schema": "imia.independent-discovery-network.v1",
            "evidence_id": "external-evidence-1", "claim_id": "claim-idvn",
            "lane": "external_reproduction", "actor_id": "external-reviewer@lab.example",
            "organization_id": "external-lab", "implementation_id": "external-impl",
            "environment_id": "external-env", "method_id": "external-method",
            "implementation_source_sha256": "e" * 64,
            "dependency_lock_sha256": "d" * 64, "environment_sha256": "f" * 64,
            "scope": "Frozen bounded domain D.", "source_sha256": "a" * 64,
            "artifact_sha256": "1" * 64, "outcome": "REPRODUCED",
            "executed_at": "2026-12-30T12:05:00Z",
            "execution_control": "REPRODUCER_CONTROLLED",
            "candidate_artifact_received_before_execution": True,
            "method_difference": "independently authored verifier method",
            "conflict_reviewed": True, "conflict_found": False,
            "irrl_review_id": "review-idvn",
        }
        packet = {
            "schema": VERIFICATION_SCHEMA,
            "packet_schema": INDEPENDENT_REPRODUCTION_PACKET_SCHEMA,
            "verification_mode": "INDEPENDENT_IMPLEMENTATION",
            "candidate_implementation_id": "candidate-impl-v1",
            "verifier_implementation_id": "external-reference-v1",
            "frozen_input_sha256": "a" * 64,
            "candidate_output_sha256": "b" * 64,
            "verifier_output_sha256": "b" * 64,
            "separate_authoring_attested": True,
            "comparison_method": "canonical-json-sha256",
            "outcome": "MATCH",
            "problem_id": "claim-idvn",
            "method_id": "external-method",
            "candidate_organization_id": "origin-lab",
            "verifier_organization_id": "external-lab",
            "candidate_source_sha256": "a" * 64,
            "verifier_source_sha256": "e" * 64,
            "dependency_lock_sha256": "d" * 64,
            "execution_environment_sha256": "f" * 64,
            "execution_log_sha256": "1" * 64,
            "execution_control": "VERIFIER_CONTROLLED",
            "candidate_artifact_received_before_execution": True,
            "candidate_artifact_received_at": "2026-12-30T11:00:00Z",
            "execution_started_at": "2026-12-30T12:00:00Z",
            "execution_completed_at": "2026-12-30T12:05:00Z",
            "conflict_of_interest_reviewed": True,
            "conflict_of_interest_found": False,
            "external_review_reference": "review-idvn",
        }
        trust = {
            "external-key-1": {
                "verifier_identity": "external-reviewer@lab.example",
                "public_key_b64": base64.b64encode(public_raw).decode("ascii"),
            }
        }
        registry = {
            "external-key-1": {
                "organization_id": "external-lab",
                "approved_for_reproduction": True,
                "approved_problem_ids": ["claim-idvn"],
            }
        }
        signed = sign_verification_receipt(
            packet,
            private_key_raw=private_raw,
            verifier_key_id="external-key-1",
            verifier_identity="external-reviewer@lab.example",
            candidate_author_identity="origin-actor",
        )
        evidence["reproduction_packet"] = signed
        return evidence, trust, registry

    def test_review_binding_requires_complete_audit_and_governance(self):
        result = self.assess()
        self.assertEqual(result["status"], "ELIGIBLE_FOR_HUMAN_ACCEPTANCE")
        self.assertTrue(result["irrl_review_binding_valid"])
        self.assertEqual(result["irrl_review_bindings"][0]["report_digest"], self.report_digest)
        self.assertFalse(result["claim_accepted"])

    def test_dossier_digest_mismatch_blocks_claim_assessment(self):
        result = self.assess(dossier_digest="d" * 64)
        self.assertEqual(result["status"], "BLOCKED")
        self.assertFalse(result["claim_accepted"])
        self.assertFalse(result["irrl_review_binding_valid"])

    def test_review_must_cite_the_exact_evidence_id(self):
        changed = dict(self.receipt)
        changed["evidence_id"] = "uncited-evidence"
        result = self.assess(evidence=changed)
        self.assertEqual(result["status"], "BLOCKED")
        self.assertTrue(any("do not cite this evidence_id" in error for error in result["errors"]))

    def test_reviewer_cannot_be_the_evidence_submitter(self):
        changed = dict(self.receipt)
        changed["actor_id"] = "irrl-reviewer"
        result = self.assess(evidence=changed)
        self.assertEqual(result["status"], "BLOCKED")
        self.assertTrue(any("submitted the evidence" in error for error in result["errors"]))

    def test_audit_row_tampering_without_event_update_blocks_binding(self):
        with self.gateway._connect() as db:
            db.execute(
                "UPDATE irrl_audits SET payload_json='{}' WHERE review_id=?",
                ("review-idvn",),
            )
        result = self.assess()
        self.assertEqual(result["status"], "BLOCKED")
        self.assertFalse(result["irrl_review_binding_valid"])


    def test_audit_row_identifier_mismatch_blocks_binding(self):
        with self.gateway._connect() as db:
            db.execute(
                "UPDATE irrl_audits SET audit_id=? WHERE review_id=?",
                ("tampered-audit-id", "review-idvn"),
            )
        result = self.assess()
        self.assertEqual(result["status"], "BLOCKED")
        self.assertFalse(result["irrl_review_binding_valid"])

    def test_governance_row_identifier_mismatch_blocks_binding(self):
        with self.gateway._connect() as db:
            db.execute(
                "UPDATE irrl_governance_decisions SET decision_id=? WHERE review_id=?",
                ("tampered-decision-id", "review-idvn"),
            )
        result = self.assess()
        self.assertEqual(result["status"], "BLOCKED")
        self.assertFalse(result["irrl_review_binding_valid"])

    def test_signed_implementation_receipt_binds_exact_idvn_evidence(self):
        private_key = Ed25519PrivateKey.generate()
        public_key = private_key.public_key().public_bytes_raw()
        receipt = {
            "schema": "imia.independent-verifier-receipt.v1",
            "receipt_id": "evidence-1",
            "run_id": "run-1",
            "candidate_digest": "b" * 64,
            "theorem_digest": "a" * 64,
            "output_digest": "c" * 64,
            "verifier_id": "independent-implementer",
            "verifier_key_id": "key-1",
            "implementation_id": "independent-impl",
            "environment_id": "independent-env",
            "toolchain": "python-3.11",
            "dependency_digest": "d" * 64,
            "command": ["python", "verify.py"],
            "method": "independent-method",
            "method_difference": "separate implementation",
            "started_at": "2026-12-30T12:00:00Z",
            "completed_at": "2026-12-30T12:01:00Z",
            "exit_code": 0,
            "outcome": "SUCCESS",
        }
        receipt["signature"] = base64.b64encode(
            private_key.sign(canonical_receipt_bytes(receipt))
        ).decode("ascii")
        evidence = dict(self.receipt, run_id="run-1", candidate_digest="b" * 64)
        result = validate_signed_implementation_receipt(
            self.claim, evidence, signed_receipt=receipt,
            trusted_public_keys={"key-1": public_key},
        )
        self.assertTrue(result["valid"])
        self.assertEqual(result["status"], "SIGNED_IMPLEMENTATION_RECEIPT_VALID")
        self.assertFalse(result["theorem_verified"])

    def test_signed_implementation_receipt_rejects_output_digest_drift(self):
        private_key = Ed25519PrivateKey.generate()
        public_key = private_key.public_key().public_bytes_raw()
        receipt = {
            "schema": "imia.independent-verifier-receipt.v1",
            "receipt_id": "evidence-1", "run_id": "run-1",
            "candidate_digest": "b" * 64, "theorem_digest": "a" * 64,
            "output_digest": "e" * 64, "verifier_id": "independent-implementer",
            "verifier_key_id": "key-1", "implementation_id": "independent-impl",
            "environment_id": "independent-env", "toolchain": "python-3.11",
            "dependency_digest": "d" * 64, "command": ["python", "verify.py"],
            "method": "independent-method", "method_difference": "separate implementation",
            "started_at": "2026-12-30T12:00:00Z", "completed_at": "2026-12-30T12:01:00Z",
            "exit_code": 0, "outcome": "SUCCESS",
        }
        receipt["signature"] = base64.b64encode(
            private_key.sign(canonical_receipt_bytes(receipt))
        ).decode("ascii")
        evidence = dict(self.receipt, run_id="run-1", candidate_digest="b" * 64)
        result = validate_signed_implementation_receipt(
            self.claim, evidence, signed_receipt=receipt,
            trusted_public_keys={"key-1": public_key},
        )
        self.assertFalse(result["valid"])
        self.assertTrue(any("output_digest" in error for error in result["errors"]))



    def signed_receipt_fixture(self):
        private_key = Ed25519PrivateKey.generate()
        public_key = private_key.public_key().public_bytes_raw()
        receipt = {
            "schema": "imia.independent-verifier-receipt.v1",
            "receipt_id": "evidence-1", "run_id": "run-1",
            "candidate_digest": "b" * 64, "theorem_digest": "a" * 64,
            "output_digest": "c" * 64, "verifier_id": "independent-implementer",
            "verifier_key_id": "key-1", "implementation_id": "independent-impl",
            "environment_id": "independent-env", "toolchain": "python-3.11",
            "dependency_digest": "d" * 64, "command": ["python", "verify.py"],
            "method": "independent-method", "method_difference": "separate implementation",
            "started_at": "2026-12-30T12:00:00Z", "completed_at": "2026-12-30T12:01:00Z",
            "exit_code": 0, "outcome": "SUCCESS",
        }
        receipt["signature"] = base64.b64encode(
            private_key.sign(canonical_receipt_bytes(receipt))
        ).decode("ascii")
        return receipt, {"key-1": public_key}

    def test_trusted_authority_assessment_requires_signed_implementation_receipt(self):
        evidence = dict(self.receipt, run_id="run-1", candidate_digest="b" * 64)
        signed, trusted_keys = self.signed_receipt_fixture()
        evidence["signed_receipt"] = signed
        result = assess_discovery_network_with_trusted_authorities(
            self.claim, [evidence],
            required_lanes=["independent_implementation"],
            gateway=self.gateway, dossier_digest=self.dossier_digest,
            trusted_public_keys=trusted_keys,
        )
        self.assertEqual(result["status"], "ELIGIBLE_FOR_HUMAN_ACCEPTANCE")
        self.assertTrue(result["signed_implementation_receipts_valid"])
        self.assertFalse(result["claim_accepted"])

    def test_trusted_authority_assessment_blocks_unsigned_implementation(self):
        result = assess_discovery_network_with_trusted_authorities(
            self.claim, [self.receipt],
            required_lanes=["independent_implementation"],
            gateway=self.gateway, dossier_digest=self.dossier_digest,
            trusted_public_keys={},
        )
        self.assertEqual(result["status"], "BLOCKED")
        self.assertFalse(result["signed_implementation_receipts_valid"])
        self.assertFalse(result["claim_accepted"])


    def test_external_reproduction_packet_binds_to_exact_idvn_evidence(self):
        evidence, verifier_keys, registry = self.external_reproduction_fixture()
        result = validate_external_reproduction_binding(
            self.claim, evidence, packet=evidence["reproduction_packet"],
            trusted_verifier_keys=verifier_keys,
            trusted_reproduction_registry=registry,
        )
        self.assertTrue(result["valid"])
        self.assertEqual(result["status"], "ELIGIBLE_FOR_EXTERNAL_REVIEW")
        self.assertFalse(result["independent_reproduction_verified"])

    def test_integrated_assessment_requires_trusted_external_reproduction(self):
        evidence, verifier_keys, registry = self.external_reproduction_fixture()
        result = assess_discovery_network_with_trusted_authorities(
            self.claim, [evidence],
            required_lanes=["external_reproduction"],
            gateway=self.gateway, dossier_digest=self.dossier_digest,
            trusted_public_keys={},
            trusted_reproduction_verifier_keys=verifier_keys,
            trusted_reproduction_registry=registry,
        )
        self.assertEqual(result["status"], "ELIGIBLE_FOR_HUMAN_ACCEPTANCE", msg=str(result.get("errors")))
        self.assertTrue(result["external_reproduction_packets_valid"])
        self.assertFalse(result["claim_accepted"])

    def test_integrated_assessment_blocks_external_reproduction_without_trust_registry(self):
        evidence, verifier_keys, _ = self.external_reproduction_fixture()
        result = assess_discovery_network_with_trusted_authorities(
            self.claim, [evidence],
            required_lanes=["external_reproduction"],
            gateway=self.gateway, dossier_digest=self.dossier_digest,
            trusted_public_keys={},
            trusted_reproduction_verifier_keys=verifier_keys,
            trusted_reproduction_registry={},
        )
        self.assertEqual(result["status"], "BLOCKED")
        self.assertFalse(result["external_reproduction_packets_valid"])

    def test_irrl_event_chain_tampering_blocks_binding(self):
        with self.gateway._connect() as db:
            db.execute("DROP TRIGGER irrl_events_no_update")
            db.execute("UPDATE irrl_events SET payload_json='{}' WHERE event_type='REPORT_SUBMITTED'")
        result = self.assess()
        self.assertEqual(result["status"], "BLOCKED")
        self.assertFalse(result["irrl_review_binding_valid"])


if __name__ == "__main__":
    unittest.main()
