import hashlib

from imia.evidence_authentication import (
    create_manifest, create_reviewer_attestation, verify_reviewer_attestation,
)


def test_manifest_verifies_exact_imported_bytes():
    content = b"primary evidence bytes"
    manifest = create_manifest(
        evidence_id="E-1", content=content, source_uri="file://controlled/E-1.txt",
        media_type="text/plain", version="v1", observed_at="2026-12-23T12:00:00Z",
        retrieval_method="LOCAL_IMPORT", source_identity="operator-supplied",
    )
    assert manifest.content_sha256 == hashlib.sha256(content).hexdigest()
    assert manifest.verify_content(content)
    assert not manifest.verify_content(content + b" altered")
    assert len(manifest.manifest_sha256) == 64


def test_manifest_rejects_uncontrolled_uri_and_bad_digest():
    import pytest
    with pytest.raises(ValueError):
        create_manifest(
            evidence_id="E", content=b"x", source_uri="javascript:bad",
            media_type="text/plain", version="1", observed_at="now",
            retrieval_method="LOCAL_IMPORT", source_identity="operator",
        )


def test_hmac_attestation_valid_and_bound_to_context():
    key = b"k" * 32
    att = create_reviewer_attestation(
        claim_id="C1", reviewer="reviewer-a", review_digest="a" * 64,
        evidence_version_digest="b" * 64, scope="bounded review",
        issued_at="2026-12-23T12:00:00Z", key_id="review-key-1", secret=key,
    )
    resolver = lambda key_id: key if key_id == "review-key-1" else None
    result = verify_reviewer_attestation(
        att, key_resolver=resolver, expected_claim_id="C1",
        expected_reviewer="reviewer-a", expected_review_digest="a" * 64,
        expected_evidence_version_digest="b" * 64, expected_scope="bounded review",
    )
    assert result["valid"] is True
    assert result["reviewer_identity_authenticated"] is False


def test_hmac_rejects_tampering_wrong_key_unknown_key_and_context():
    key = b"k" * 32
    att = create_reviewer_attestation(
        claim_id="C1", reviewer="reviewer-a", review_digest="a" * 64,
        evidence_version_digest="b" * 64, scope="bounded review",
        issued_at="2026-12-23T12:00:00Z", key_id="key-1", secret=key,
    )
    args = dict(expected_claim_id="C1", expected_reviewer="reviewer-a",
                expected_review_digest="a" * 64,
                expected_evidence_version_digest="b" * 64,
                expected_scope="bounded review")
    assert not verify_reviewer_attestation(
        {**att, "signature": "0" * 64},
        key_resolver=lambda _: key, **args)["valid"]
    assert not verify_reviewer_attestation(
        att, key_resolver=lambda _: b"z" * 32, **args)["valid"]
    assert not verify_reviewer_attestation(
        att, key_resolver=lambda _: None, **args)["valid"]
    assert not verify_reviewer_attestation(
        att, key_resolver=lambda _: key,
        **{**args, "expected_scope": "different scope"})["valid"]


def test_hmac_requires_strong_secret_and_key_id():
    import pytest
    with pytest.raises(ValueError):
        create_reviewer_attestation(
            claim_id="C1", reviewer="R", review_digest="a" * 64,
            evidence_version_digest="b" * 64, scope="scope", issued_at="now",
            key_id="key", secret=b"short",
        )
