import base64
import hashlib
import json
import unittest
from datetime import datetime, timedelta, timezone

import pytest

from imia.evidence_provenance import (
    verify_evidence_provenance,
    verify_provenance_result_fingerprint,
)

pytest.importorskip("cryptography")
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey


class EvidenceProvenanceTests(unittest.TestCase):
    def setUp(self):
        self.private = Ed25519PrivateKey.generate()
        public = self.private.public_key().public_bytes(
            encoding=serialization.Encoding.Raw,
            format=serialization.PublicFormat.Raw,
        )
        self.trust = {"key-1": {
            "public_key_b64": base64.b64encode(public).decode(),
            "issuer": "trusted-ci", "allowed_workflows": ["proof-check"],
            "revoked": False,
        }}
        self.now = datetime(2026, 12, 24, 12, 0, tzinfo=timezone.utc)
        self.payload = {
            "schema": "imia.evidence-provenance-attestation.v1",
            "attestation_id": "att-001", "issuer": "trusted-ci",
            "key_id": "key-1", "workflow": "proof-check", "run_id": "run-123",
            "source_commit": "a" * 40, "subject_name": "proof.bin",
            "subject_sha256": hashlib.sha256(b"proof").hexdigest(),
            "dependency_lock_sha256": hashlib.sha256(b"lock").hexdigest(),
            "issued_at": "2026-12-24T11:00:00Z",
            "expires_at": "2026-12-25T11:00:00Z",
        }

    def signed(self):
        canonical = json.dumps(self.payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode()
        return {**self.payload, "signature": base64.b64encode(self.private.sign(canonical)).decode()}

    def verify(self, **kwargs):
        values = {
            "trust_store": self.trust, "expected_commit": "a" * 40,
            "expected_subject_sha256": self.payload["subject_sha256"],
            "expected_dependency_lock_sha256": self.payload["dependency_lock_sha256"],
            "expected_workflow": "proof-check", "now": self.now,
        }
        values.update(kwargs)
        return verify_evidence_provenance(self.signed(), **values)

    def test_valid_signed_attestation_passes(self):
        result = self.verify()
        self.assertEqual(result["status"], "VERIFIED")
        self.assertTrue(result["signature_verified"])
        self.assertTrue(verify_provenance_result_fingerprint(result))
        self.assertFalse(result["limits"]["scientific_or_mathematical_claim_validated"])

    def test_signature_tampering_fails(self):
        record = self.signed()
        record["run_id"] = "forged-run"
        result = verify_evidence_provenance(record, trust_store=self.trust, expected_commit="a" * 40, expected_subject_sha256=self.payload["subject_sha256"], expected_dependency_lock_sha256=self.payload["dependency_lock_sha256"], expected_workflow="proof-check", now=self.now)
        self.assertEqual(result["status"], "BLOCKED")
        self.assertIn("SIGNATURE_INVALID", result["blockers"])

    def test_revoked_key_fails(self):
        trust = {"key-1": {**self.trust["key-1"], "revoked": True}}
        result = self.verify(trust_store=trust)
        self.assertIn("SIGNING_KEY_REVOKED", result["blockers"])

    def test_revoked_attestation_fails(self):
        result = self.verify(revoked_attestation_ids={"att-001"})
        self.assertIn("ATTESTATION_REVOKED", result["blockers"])

    def test_expired_attestation_fails(self):
        result = self.verify(now=self.now + timedelta(days=3))
        self.assertIn("ATTESTATION_EXPIRED", result["blockers"])

    def test_commit_digest_and_workflow_mismatches_fail(self):
        result = self.verify(expected_commit="b" * 40, expected_subject_sha256="0" * 64, expected_dependency_lock_sha256="1" * 64, expected_workflow="different-workflow")
        self.assertIn("SOURCE_COMMIT_MISMATCH", result["blockers"])
        self.assertIn("SUBJECT_ARTIFACT_DIGEST_MISMATCH", result["blockers"])
        self.assertIn("DEPENDENCY_LOCK_DIGEST_MISMATCH", result["blockers"])
        self.assertIn("EXPECTED_WORKFLOW_MISMATCH", result["blockers"])

    def test_unknown_key_fails(self):
        result = self.verify(trust_store={})
        self.assertIn("UNTRUSTED_SIGNING_KEY", result["blockers"])

    def test_verification_fingerprint_detects_mutation(self):
        result = self.verify()
        result["status"] = "VERIFIED_WITHOUT_SIGNATURE"
        self.assertFalse(verify_provenance_result_fingerprint(result))


if __name__ == "__main__":
    unittest.main()
