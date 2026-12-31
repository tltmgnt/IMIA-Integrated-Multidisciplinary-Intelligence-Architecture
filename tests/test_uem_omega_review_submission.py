"""Tests for signed semantic-review authorization receipts."""
import hashlib
import json
import sys
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from uem_omega_event_intake import ingest_observation
from uem_omega_semantic_review import review_candidate
from uem_omega_signed_review_auth import signed_review_payload, ReviewerAuthorizationError
from uem_omega_review_submission import (
    authorize_signed_review, verify_authorization_receipt,
)


class ReviewAuthorizationReceiptTests(unittest.TestCase):
    def setUp(self):
        self.private = Ed25519PrivateKey.generate()
        self.public = self.private.public_key().public_bytes(
            serialization.Encoding.Raw, serialization.PublicFormat.Raw
        )
        self.key_id = hashlib.sha256(self.public).hexdigest()
        candidate = ingest_observation({
            "source_id": "receipt-test", "observed_at": "2026-12-31T12:00:00Z",
            "source_trust": "TRUSTED", "severity": "S2",
            "description": "receipt authorization test", "candidate_class": "KNOWN",
            "evidence_refs": ["sha256:receipt-artifact"],
        })
        self.review = review_candidate(
            candidate, canonical_event_ids={"E001"}, decision="REVALIDATE",
            reviewer_id="Receipt Test Reviewer", rationale="Test only.",
            evidence_refs=["sha256:receipt-artifact", "sha256:review"],
            tested_commit_sha="b" * 40, human_approval_confirmed=True,
        )
        self.signature = self.private.sign(signed_review_payload(self.review)).hex()
        self.temp = tempfile.TemporaryDirectory()
        self.registry = Path(self.temp.name) / "registry.json"
        self.registry.write_text(json.dumps({
            "schema": "imia.trusted_reviewer_keys.v1",
            "keys": [{
                "key_id": self.key_id, "reviewer_full_name": self.review.reviewer_id,
                "public_key_hex": self.public.hex(), "status": "ACTIVE",
                "valid_from": "2026-01-01T00:00:00Z", "valid_until": "2027-01-01T00:00:00Z",
            }],
        }), encoding="utf-8")

    def tearDown(self):
        self.temp.cleanup()

    def authorize(self, **kwargs):
        args = dict(review=self.review, key_id=self.key_id,
                    signature_hex=self.signature, registry_path=self.registry,
                    verification_time="2026-12-31T13:00:00Z")
        args.update(kwargs)
        return authorize_signed_review(**args)

    def test_valid_signature_emits_bound_nonpromotion_receipt(self):
        receipt = self.authorize()
        self.assertTrue(verify_authorization_receipt(receipt))
        self.assertEqual(receipt.review_digest, self.review.record_sha256)
        self.assertEqual(receipt.tested_commit_sha, self.review.tested_commit_sha)
        self.assertEqual(receipt.verification_time, "2026-12-31T13:00:00Z")
        self.assertFalse(receipt.canonical_catalog_mutated)
        self.assertEqual(receipt.tect_x_decision, "NOT_ISSUED")

    def test_invalid_signature_emits_no_receipt(self):
        with self.assertRaises(ReviewerAuthorizationError):
            self.authorize(signature_hex="0" * 128)

    def test_receipt_tampering_detected(self):
        receipt = self.authorize()
        self.assertFalse(verify_authorization_receipt(
            replace(receipt, decision="ACCEPT")
        ))

    def test_promotion_claim_rejected(self):
        receipt = self.authorize()
        self.assertFalse(verify_authorization_receipt(
            replace(receipt, tect_x_decision="ACCEPT")
        ))


if __name__ == "__main__":
    unittest.main()
