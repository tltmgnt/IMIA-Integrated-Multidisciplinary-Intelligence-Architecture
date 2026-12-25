from __future__ import annotations

import base64
import hashlib

import pytest

pytest.importorskip("cryptography")
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from imia.w27_19_operational_independence_evidence import (
    DEFAULT_REQUIRED_DIMENSIONS,
    assess_witness_independence_evidence,
    canonical_attestation_payload,
)


def _witness(witness_id, domain):
    reviewer = Ed25519PrivateKey.generate()
    records = []
    for dimension in DEFAULT_REQUIRED_DIMENSIONS:
        evidence = f"evidence:{witness_id}:{dimension}"
        digest = hashlib.sha256(evidence.encode()).hexdigest()
        values = dict(
            witness_id=witness_id,
            operational_domain=domain,
            dimension=dimension,
            evidence_ref=evidence,
            evidence_sha256=digest,
            reviewer_id=f"reviewer-{witness_id}",
            reviewer_domain=f"review-domain-{witness_id}",
        )
        signature = reviewer.sign(canonical_attestation_payload(**values))
        records.append({
            **{key: value for key, value in values.items() if key not in {"witness_id", "operational_domain"}},
            "reviewer_public_key": reviewer.public_key(),
            "signature": base64.b64encode(signature).decode(),
        })
    return {"witness_id": witness_id, "operational_domain": domain, "attestations": records}


def test_complete_signed_evidence_from_two_claimed_domains_is_reported():
    result = assess_witness_independence_evidence(
        witnesses=[_witness("a", "domain-a"), _witness("b", "domain-b")]
    )
    assert result["valid"] and result["quorum_reached"]
    assert result["complete_witness_count"] == 2
    assert result["operational_domain_independence_established"] is False
    assert result["evidence_references_content_verified"] is False


def test_missing_required_dimension_fails_closed():
    witness = _witness("a", "domain-a")
    witness["attestations"].pop()
    result = assess_witness_independence_evidence(
        witnesses=[witness, _witness("b", "domain-b")]
    )
    assert not result["valid"]
    assert "key_custody" in result["witness_profiles"][0]["missing_dimensions"]


def test_tampered_payload_signature_is_rejected():
    witness = _witness("a", "domain-a")
    witness["attestations"][0]["evidence_ref"] = "substituted-reference"
    result = assess_witness_independence_evidence(
        witnesses=[witness, _witness("b", "domain-b")]
    )
    assert not result["valid"]
    assert result["witness_profiles"][0]["verified_attestation_count"] == len(DEFAULT_REQUIRED_DIMENSIONS) - 1


def test_same_claimed_domain_does_not_meet_domain_threshold():
    result = assess_witness_independence_evidence(
        witnesses=[_witness("a", "shared"), _witness("b", "shared")]
    )
    assert not result["valid"]
    assert result["distinct_claimed_operational_domains"] == ["shared"]


def test_duplicate_witness_ids_fail_closed():
    witness = _witness("a", "domain-a")
    result = assess_witness_independence_evidence(witnesses=[witness, witness])
    assert not result["valid"]
    assert "duplicate witness_id" in result["errors"][0]


def test_invalid_digest_and_signature_are_not_counted():
    witness = _witness("a", "domain-a")
    witness["attestations"][0]["evidence_sha256"] = "bad"
    result = assess_witness_independence_evidence(
        witnesses=[witness, _witness("b", "domain-b")]
    )
    assert not result["valid"]
    assert result["witness_profiles"][0]["verified_attestation_count"] == len(DEFAULT_REQUIRED_DIMENSIONS) - 1


def test_threshold_validation_rejects_boolean_and_zero():
    witness = _witness("a", "domain-a")
    assert not assess_witness_independence_evidence(
        witnesses=[witness], minimum_distinct_operational_domains=True
    )["valid"]
    assert not assess_witness_independence_evidence(
        witnesses=[witness], minimum_distinct_operational_domains=0
    )["valid"]


def test_custom_required_dimensions_are_supported():
    witness = _witness("a", "domain-a")
    result = assess_witness_independence_evidence(
        witnesses=[witness], required_dimensions=["ownership"],
        minimum_distinct_operational_domains=1,
    )
    assert result["valid"]
    assert result["required_dimensions"] == ["ownership"]
