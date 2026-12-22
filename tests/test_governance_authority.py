import unittest
from datetime import datetime, timezone
from imia.workflow import run_problem
from imia.integration_acceptance import example, digest
from imia.temporal_registry import TemporalRegistry
from imia.evidence_lifecycle import EvidenceLifecycle
from imia.governance_authority import GovernanceAuthority


class GovernanceTests(unittest.TestCase):
    def setUp(self):
        self.reg = TemporalRegistry(":memory:")
        self.key = b"k" * 32
        self.life = EvidenceLifecycle(self.reg, {"reviewer"})
        self.authority = GovernanceAuthority(self.reg, self.life, {
            "reviewer": {"key": self.key, "roles": ["scientific_reviewer"]}})
        self.artifact = run_problem(example())
        self.reg.put("claim-1", self.artifact, {})
        pin = digest(self.artifact)
        records = [{"researcher": "external", "institution": "lab",
                    "artifact_digest": pin, "version": 1, "outcome": "REPRODUCED",
                    "evidence_uri": "urn:evidence:1", "evidence_digest": "a" * 64}]
        manifest = {"artifact_digest": pin, "version": 1, "producer": "producer",
                    "issued_at": "2026-01-01T00:00:00Z",
                    "expires_at": "2026-02-01T00:00:00Z",
                    "reproductions": records, "evidence_sufficiency": "SUFFICIENT",
                    "review": {"reviewer": "reviewer", "decision": "APPROVE",
                        "rationale": "metadata fixture", "artifact_digest": pin,
                        "version": 1, "evidence_digest": digest(records)}}
        self.life.register("claim-1", manifest)
        self.pin, self.evidence_pin = pin, digest(records)
        self.now = datetime(2026, 1, 2, tzinfo=timezone.utc)

    def tearDown(self):
        self.reg.close()

    def request(self, **overrides):
        args = {"actor": "reviewer", "role": "scientific_reviewer",
            "node": "claim-1", "version": 1, "artifact_digest": self.pin,
            "evidence_digest": self.evidence_pin, "decision": "APPROVE",
            "rationale": "Reviewed pinned evidence", "issued_at": "2026-01-02T00:00:00Z"}
        args.update(overrides)
        payload = self.authority.payload(**{k: args[k] for k in (
            "actor", "role", "node", "version", "artifact_digest",
            "evidence_digest", "decision", "rationale", "issued_at")})
        payload["key_version"] = self.authority.principals["reviewer"]["key_version"]
        args["signature"] = self.authority.signature(payload, self.key)
        args["now"] = self.now
        return args

    def test_signed_review_is_persisted_and_applied(self):
        result = self.authority.record_review(**self.request())
        self.assertEqual(result["status"], "RECORDED")
        self.assertEqual(self.reg.snapshot()["claim-1"]["review"], "approved")
        self.assertEqual(len(self.authority.history("claim-1")), 1)
        self.assertFalse(result["identity_provider_verified"])
        self.assertTrue(self.authority.verify_audit()["valid"])

    def test_tampered_signature_rejected(self):
        args = self.request()
        args["rationale"] = "tampered after signing"
        with self.assertRaises(PermissionError):
            self.authority.record_review(**args)
        self.assertEqual(self.authority.history("claim-1"), [])

    def test_role_and_evidence_pin_enforced(self):
        with self.assertRaises(PermissionError):
            self.authority.record_review(**self.request(role="administrator"))
        with self.assertRaises(ValueError):
            self.authority.record_review(**self.request(evidence_digest="0" * 64))

    def test_future_attestation_rejected(self):
        with self.assertRaises(ValueError):
            self.authority.record_review(**self.request(issued_at="2027-01-01T00:00:00Z"))

    def test_stale_version_rejected(self):
        self.reg.put("claim-1", self.artifact, {})
        with self.assertRaises(ValueError):
            self.authority.record_review(**self.request())

    def test_expired_evidence_rejected(self):
        args = self.request()
        args["now"] = datetime(2026, 2, 2, tzinfo=timezone.utc)
        with self.assertRaises(ValueError):
            self.authority.record_review(**args)

    def test_unsigned_approval_path_blocked_after_authority_install(self):
        with self.assertRaises(PermissionError):
            self.reg.review("claim-1", True)

    def test_exact_attestation_replay_rejected(self):
        args = self.request()
        self.authority.record_review(**args)
        with self.assertRaises(PermissionError):
            self.authority.record_review(**args)
        self.assertEqual(len(self.authority.audit_history()), 1)

    def test_audit_chain_is_append_only_and_detects_corruption(self):
        self.authority.record_review(**self.request())
        with self.assertRaises(Exception):
            self.reg.db.execute("UPDATE governance_audit SET actor='intruder' WHERE seq=1")
        self.assertTrue(self.authority.verify_audit()["valid"])

    def test_revoked_principal_cannot_attest(self):
        self.authority.revoke_principal("reviewer", "credential compromise")
        with self.assertRaises(PermissionError):
            self.authority.record_review(**self.request())

    def test_key_rotation_invalidates_old_signature_and_accepts_new_key(self):
        old_request = self.request()
        new_key = b"n" * 32
        rotated = self.authority.rotate_principal("reviewer", new_key)
        self.assertEqual(rotated["key_version"], 2)
        with self.assertRaises(PermissionError):
            self.authority.record_review(**old_request)
        self.key = new_key
        result = self.authority.record_review(**self.request())
        self.assertEqual(result["key_version"], 2)
        self.assertEqual(self.authority.verify_audit()["records_checked"], 2)

    def test_external_audit_anchor_receipt_is_verifiable(self):
        class TestAnchor:
            service_id = "independent-test-anchor"
            def anchor(self, sequence, head_hash):
                return {"sequence": sequence, "head_hash": head_hash,
                        "receipt_id": "receipt-001"}
        self.authority.revoke_principal("reviewer", "test event")
        anchored = self.authority.anchor_audit(TestAnchor())
        self.assertEqual(anchored["audit_sequence"], 1)
        result = self.authority.verify_anchor(
            lambda service, seq, head, receipt:
                service == "independent-test-anchor" and
                receipt["sequence"] == seq and receipt["head_hash"] == head)
        self.assertTrue(result["valid"])
        self.assertEqual(result["anchors_checked"], 1)
