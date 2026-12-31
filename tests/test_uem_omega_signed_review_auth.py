"""Adversarial tests for UEM-Ω authenticated reviewer authorization."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from uem_omega_event_intake import ingest_observation
from uem_omega_semantic_review import review_candidate
from uem_omega_signed_review_auth import (
    ReviewerAuthorizationError,
    signed_review_payload,
    verify_signed_review,
)

class SignedReviewerAuthorizationTests(unittest.TestCase):
    def setUp(self):
        self.private = Ed25519PrivateKey.generate()
        self.public = self.private.public_key().public_bytes(
            encoding=serialization.Encoding.Raw,
            format=serialization.PublicFormat.Raw,
        )
        import hashlib
        self.key_id = hashlib.sha256(self.public).hexdigest()
        self.review = review_candidate(
            ingest_observation({
                "source_id": "auth-test", "observed_at": "2026-12-31T12:00:00Z",
                "source_trust": "TRUSTED", "severity": "S2",
                "description": "review auth test", "candidate_class": "KNOWN",
                "evidence_refs": ["sha256:artifact-auth"],
            }),
            canonical_event_ids={"E001"}, decision="REVALIDATE",
            reviewer_id="Verified Test Reviewer", rationale="Adversarial test record.",
            evidence_refs=["sha256:artifact-auth", "sha256:review-auth"],
            tested_commit_sha="a" * 40, human_approval_confirmed=True,
        )
        self.signature = self.private.sign(signed_review_payload(self.review)).hex()
        self.temp = tempfile.TemporaryDirectory()
        self.registry = Path(self.temp.name) / "keys.json"
        self.write_registry([{
            "key_id": self.key_id, "reviewer_full_name": "Verified Test Reviewer",
            "public_key_hex": self.public.hex(), "status": "ACTIVE",
        }])

    def tearDown(self):
        self.temp.cleanup()

    def write_registry(self, keys):
        for entry in keys:
            entry.setdefault("valid_from", "2026-01-01T00:00:00Z")
            entry.setdefault("valid_until", "2027-01-01T00:00:00Z")
        self.registry.write_text(json.dumps({
            "schema": "imia.trusted_reviewer_keys.v1", "keys": keys,
        }), encoding="utf-8")

    def verify(self, **overrides):
        args = dict(review=self.review, key_id=self.key_id,
                    signature_hex=self.signature, registry_path=self.registry,
                    verification_time="2026-12-31T13:00:00Z")
        args.update(overrides)
        return verify_signed_review(**args)

    def test_valid_enrolled_signature(self):
        self.assertTrue(self.verify())

    def test_empty_registry_fails_closed(self):
        self.write_registry([])
        with self.assertRaises(ReviewerAuthorizationError): self.verify()

    def test_unknown_key_rejected(self):
        with self.assertRaises(ReviewerAuthorizationError):
            self.verify(key_id="0" * 64)

    def test_revoked_key_rejected(self):
        self.write_registry([{
            "key_id": self.key_id, "reviewer_full_name": "Verified Test Reviewer",
            "public_key_hex": self.public.hex(), "status": "REVOKED",
        }])
        with self.assertRaises(ReviewerAuthorizationError): self.verify()

    def test_reviewer_name_mismatch_rejected(self):
        self.write_registry([{
            "key_id": self.key_id, "reviewer_full_name": "Different Reviewer",
            "public_key_hex": self.public.hex(), "status": "ACTIVE",
        }])
        with self.assertRaises(ReviewerAuthorizationError): self.verify()

    def test_payload_tampering_rejected(self):
        from dataclasses import replace
        changed = replace(self.review, rationale="tampered")
        with self.assertRaises(ReviewerAuthorizationError):
            self.verify(review=changed)

    def test_signature_tampering_rejected(self):
        bad = ("0" if self.signature[0] != "0" else "1") + self.signature[1:]
        with self.assertRaises(ReviewerAuthorizationError): self.verify(signature_hex=bad)

    def test_registry_fingerprint_mismatch_rejected(self):
        self.write_registry([{
            "key_id": self.key_id, "reviewer_full_name": "Verified Test Reviewer",
            "public_key_hex": "11" * 32, "status": "ACTIVE",
        }])
        with self.assertRaises(ReviewerAuthorizationError): self.verify()

    def test_key_not_yet_valid_rejected(self):
        self.write_registry([{
            "key_id": self.key_id, "reviewer_full_name": "Verified Test Reviewer",
            "public_key_hex": self.public.hex(), "status": "ACTIVE",
            "valid_from": "2027-01-01T00:00:00Z", "valid_until": "2028-01-01T00:00:00Z",
        }])
        with self.assertRaises(ReviewerAuthorizationError): self.verify()

    def test_expired_key_rejected(self):
        self.write_registry([{
            "key_id": self.key_id, "reviewer_full_name": "Verified Test Reviewer",
            "public_key_hex": self.public.hex(), "status": "ACTIVE",
            "valid_from": "2025-01-01T00:00:00Z", "valid_until": "2026-01-01T00:00:00Z",
        }])
        with self.assertRaises(ReviewerAuthorizationError): self.verify()

    def test_revocation_effective_at_and_after_timestamp(self):
        self.write_registry([{
            "key_id": self.key_id, "reviewer_full_name": "Verified Test Reviewer",
            "public_key_hex": self.public.hex(), "status": "ACTIVE",
            "valid_from": "2026-01-01T00:00:00Z", "valid_until": "2027-01-01T00:00:00Z",
            "revoked_at": "2026-12-31T13:00:00Z",
        }])
        with self.assertRaises(ReviewerAuthorizationError): self.verify()

    def test_revocation_not_yet_effective_allows_verification(self):
        self.write_registry([{
            "key_id": self.key_id, "reviewer_full_name": "Verified Test Reviewer",
            "public_key_hex": self.public.hex(), "status": "ACTIVE",
            "valid_from": "2026-01-01T00:00:00Z", "valid_until": "2027-01-01T00:00:00Z",
            "revoked_at": "2026-12-31T13:01:00Z",
        }])
        self.assertTrue(self.verify())

    def test_non_utc_verification_time_rejected(self):
        with self.assertRaises(ReviewerAuthorizationError):
            self.verify(verification_time="2026-12-31T13:00:00+01:00")

    def test_malformed_validity_metadata_fails_closed(self):
        self.write_registry([{
            "key_id": self.key_id, "reviewer_full_name": "Verified Test Reviewer",
            "public_key_hex": self.public.hex(), "status": "ACTIVE",
            "valid_from": "not-a-time", "valid_until": "2027-01-01T00:00:00Z",
        }])
        with self.assertRaises(ReviewerAuthorizationError): self.verify()

    def test_duplicate_key_id_rejected(self):
        entry = {"key_id": self.key_id, "reviewer_full_name": "Verified Test Reviewer",
                 "public_key_hex": self.public.hex(), "status": "ACTIVE"}
        self.write_registry([entry, entry])
        with self.assertRaises(ReviewerAuthorizationError): self.verify()

if __name__ == "__main__":
    unittest.main()
