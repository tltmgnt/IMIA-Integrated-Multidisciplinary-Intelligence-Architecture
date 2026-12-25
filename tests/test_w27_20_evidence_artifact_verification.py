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
from imia.w27_20_evidence_artifact_verification import (
    verify_witness_evidence_artifacts,
)


def _witness(witness_id, domain):
    reviewer = Ed25519PrivateKey.generate()
    records = []
    artifacts = {}
    for dimension in DEFAULT_REQUIRED_DIMENSIONS:
        reference = f"artifact://{witness_id}/{dimension}"
        content = f"actual evidence bytes for {witness_id}:{dimension}".encode()
        digest = hashlib.sha256(content).hexdigest()
        artifacts[reference] = content
        values = dict(
            witness_id=witness_id,
            operational_domain=domain,
            dimension=dimension,
            evidence_ref=reference,
            evidence_sha256=digest,
            reviewer_id=f"reviewer-{witness_id}",
            reviewer_domain=f"review-domain-{witness_id}",
        )
        records.append({
            **{key: value for key, value in values.items() if key not in {"witness_id", "operational_domain"}},
            "reviewer_public_key": reviewer.public_key(),
            "signature": base64.b64encode(reviewer.sign(canonical_attestation_payload(**values))).decode(),
        })
    return {"witness_id": witness_id, "operational_domain": domain, "attestations": records}, artifacts


def test_all_signed_artifacts_are_retrieved_and_digest_verified():
    a, aa = _witness("a", "domain-a")
    b, bb = _witness("b", "domain-b")
    result = verify_witness_evidence_artifacts(
        witnesses=[a, b], evidence_artifacts={**aa, **bb}
    )
    assert result["valid"] and result["content_verified"]
    assert result["verified_artifact_count"] == 2 * len(DEFAULT_REQUIRED_DIMENSIONS)
    assert result["artifact_source_authenticity_established"] is False


def test_missing_artifact_fails_closed():
    a, aa = _witness("a", "domain-a")
    b, bb = _witness("b", "domain-b")
    aa.pop(next(iter(aa)))
    result = verify_witness_evidence_artifacts(
        witnesses=[a, b], evidence_artifacts={**aa, **bb}
    )
    assert not result["valid"]
    assert result["missing_artifacts"]


def test_digest_mismatch_fails_closed():
    a, aa = _witness("a", "domain-a")
    b, bb = _witness("b", "domain-b")
    first = next(iter(aa))
    aa[first] = b"tampered bytes"
    result = verify_witness_evidence_artifacts(
        witnesses=[a, b], evidence_artifacts={**aa, **bb}
    )
    assert not result["valid"]
    assert result["digest_mismatches"][0]["evidence_ref"] == first


def test_invalid_signature_cannot_become_content_verified():
    a, aa = _witness("a", "domain-a")
    b, bb = _witness("b", "domain-b")
    a["attestations"][0]["signature"] = base64.b64encode(b"bad").decode()
    result = verify_witness_evidence_artifacts(
        witnesses=[a, b], evidence_artifacts={**aa, **bb}
    )
    assert not result["valid"]
    assert result["signed_evidence_assessment_valid"] is False


def test_artifacts_must_be_explicit_bytes_not_paths_or_strings():
    a, _ = _witness("a", "domain-a")
    b, bb = _witness("b", "domain-b")
    result = verify_witness_evidence_artifacts(
        witnesses=[a, b], evidence_artifacts={"artifact": "/tmp/evidence.pdf", **bb}
    )
    assert not result["valid"]
    assert "must be bytes" in result["errors"][0]


def test_custom_dimensions_and_domain_threshold_are_forwarded():
    a, aa = _witness("a", "domain-a")
    result = verify_witness_evidence_artifacts(
        witnesses=[a],
        evidence_artifacts=aa,
        required_dimensions=["ownership"],
        minimum_distinct_operational_domains=1,
    )
    assert result["valid"]
    assert result["verified_artifact_count"] == 1
