from __future__ import annotations

import base64
import hashlib

import pytest

pytest.importorskip("cryptography")
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from imia.w27_19_operational_independence_evidence import (
    DEFAULT_REQUIRED_DIMENSIONS,
    canonical_attestation_payload,
)
from imia.w27_22_governed_evidence_pipeline import (
    verify_governed_evidence_acquisition,
)


def _fixtures():
    witnesses = []
    records = []
    for witness_id, domain in (("witness-a", "domain-a"), ("witness-b", "domain-b")):
        private_key = Ed25519PrivateKey.generate()
        attestations = []
        for dimension in DEFAULT_REQUIRED_DIMENSIONS:
            reference = f"https://evidence.example.org/{witness_id}/{dimension}.pdf"
            content = f"evidence:{witness_id}:{dimension}".encode()
            digest = hashlib.sha256(content).hexdigest()
            payload = {
                "witness_id": witness_id,
                "operational_domain": domain,
                "dimension": dimension,
                "evidence_ref": reference,
                "evidence_sha256": digest,
                "reviewer_id": f"reviewer-{witness_id}",
                "reviewer_domain": f"review-domain-{witness_id}",
            }
            attestations.append({
                **{key: value for key, value in payload.items() if key not in {"witness_id", "operational_domain"}},
                "reviewer_public_key": private_key.public_key(),
                "signature": base64.b64encode(
                    private_key.sign(canonical_attestation_payload(**payload))
                ).decode(),
            })
            records.append({
                "evidence_ref": reference,
                "requested_url": reference,
                "final_url": reference,
                "http_status": 200,
                "redirect_count": 0,
                "tls_verified": True,
                "content_type": "application/pdf",
                "content_length": len(content),
                "content": content,
                "expected_sha256": digest,
                "acquired_at": "2026-12-25T12:00:00Z",
            })
        witnesses.append({
            "witness_id": witness_id,
            "operational_domain": domain,
            "attestations": attestations,
        })
    return witnesses, records


def test_composes_policy_and_signed_reference_verification():
    witnesses, records = _fixtures()
    result = verify_governed_evidence_acquisition(
        witnesses=witnesses,
        acquisition_records=records,
        allowed_hosts=["evidence.example.org"],
    )
    assert result["valid"]
    assert result["acquisition_policy_valid"]
    assert result["signed_content_verification_valid"]
    assert result["exact_signed_reference_coverage"]
    assert result["accepted_artifact_count"] == 2 * len(DEFAULT_REQUIRED_DIMENSIONS)
    assert result["artifact_bytes_returned"] is False
    assert result["network_access_performed"] is False


def test_rejected_acquisition_batch_never_reaches_signed_verifier():
    witnesses, records = _fixtures()
    records[0]["requested_url"] = "https://attacker.example.org/evidence.pdf"
    records[0]["final_url"] = records[0]["requested_url"]
    result = verify_governed_evidence_acquisition(
        witnesses=witnesses,
        acquisition_records=records,
        allowed_hosts=["evidence.example.org"],
    )
    assert not result["valid"]
    assert not result["acquisition_policy_valid"]
    assert not result["signed_content_verification_valid"]
    assert result["accepted_artifact_count"] == 0


def test_signed_digest_mismatch_fails_pipeline_even_if_receipt_digest_matches():
    witnesses, records = _fixtures()
    records[0]["content"] = b"tampered"
    records[0]["content_length"] = len(records[0]["content"])
    records[0]["expected_sha256"] = hashlib.sha256(records[0]["content"]).hexdigest()
    result = verify_governed_evidence_acquisition(
        witnesses=witnesses,
        acquisition_records=records,
        allowed_hosts=["evidence.example.org"],
    )
    assert not result["valid"]
    assert result["acquisition_policy_valid"]
    assert not result["signed_content_verification_valid"]


def test_unreferenced_extra_artifact_fails_exact_coverage():
    witnesses, records = _fixtures()
    content = b"extra"
    records.append({
        "evidence_ref": "https://evidence.example.org/unreferenced.pdf",
        "requested_url": "https://evidence.example.org/unreferenced.pdf",
        "final_url": "https://evidence.example.org/unreferenced.pdf",
        "http_status": 200,
        "redirect_count": 0,
        "tls_verified": True,
        "content_type": "application/pdf",
        "content_length": len(content),
        "content": content,
        "expected_sha256": hashlib.sha256(content).hexdigest(),
        "acquired_at": "2026-12-25T12:00:00Z",
    })
    result = verify_governed_evidence_acquisition(
        witnesses=witnesses,
        acquisition_records=records,
        allowed_hosts=["evidence.example.org"],
    )
    assert not result["valid"]
    assert result["unexpected_references"] == [
        "https://evidence.example.org/unreferenced.pdf"
    ]


def test_missing_signed_reference_fails_pipeline():
    witnesses, records = _fixtures()
    records.pop()
    result = verify_governed_evidence_acquisition(
        witnesses=witnesses,
        acquisition_records=records,
        allowed_hosts=["evidence.example.org"],
    )
    assert not result["valid"]
    assert not result["exact_signed_reference_coverage"]
    assert result["missing_references"]


def test_invalid_signature_prevents_pipeline_acceptance():
    witnesses, records = _fixtures()
    witnesses[0]["attestations"][0]["signature"] = base64.b64encode(b"invalid").decode()
    result = verify_governed_evidence_acquisition(
        witnesses=witnesses,
        acquisition_records=records,
        allowed_hosts=["evidence.example.org"],
    )
    assert not result["valid"]
    assert not result["signed_content_verification_valid"]
