import base64

import pytest

pytest.importorskip("cryptography")
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from imia.domain_model import VERIFICATION_SCHEMA
from imia.signed_verification import (
    sign_verification_receipt,
    validate_signed_independent_verification,
)


def _fixture():
    private = Ed25519PrivateKey.generate()
    private_raw = private.private_bytes(
        encoding=serialization.Encoding.Raw,
        format=serialization.PrivateFormat.Raw,
        encryption_algorithm=serialization.NoEncryption(),
    )
    public_raw = private.public_key().public_bytes(
        encoding=serialization.Encoding.Raw,
        format=serialization.PublicFormat.Raw,
    )
    record = {
        "schema": VERIFICATION_SCHEMA,
        "verification_mode": "INDEPENDENT_IMPLEMENTATION",
        "candidate_implementation_id": "candidate-v1",
        "verifier_implementation_id": "reference-v1",
        "frozen_input_sha256": "a" * 64,
        "candidate_output_sha256": "b" * 64,
        "verifier_output_sha256": "b" * 64,
        "separate_authoring_attested": True,
        "comparison_method": "canonical-json-sha256",
        "outcome": "MATCH",
    }
    trust = {
        "reviewer-key-01": {
            "verifier_identity": "independent-reviewer@example.org",
            "public_key_b64": base64.b64encode(public_raw).decode("ascii"),
        }
    }
    signed = sign_verification_receipt(
        record,
        private_key_raw=private_raw,
        verifier_key_id="reviewer-key-01",
        verifier_identity="independent-reviewer@example.org",
        candidate_author_identity="candidate-author@example.org",
    )
    return signed, trust


def test_trusted_ed25519_receipt_verifies():
    record, trust = _fixture()
    result = validate_signed_independent_verification(record, trust)
    assert result["valid"]
    assert result["signature_verified"]
    assert result["claim_promotion"] is False


def test_tampered_receipt_fails_signature():
    record, trust = _fixture()
    record["candidate_output_sha256"] = "c" * 64
    assert not validate_signed_independent_verification(record, trust)["valid"]


def test_untrusted_key_is_rejected():
    record, _ = _fixture()
    assert not validate_signed_independent_verification(record, {})["valid"]


def test_registry_identity_mismatch_is_rejected():
    record, trust = _fixture()
    trust["reviewer-key-01"]["verifier_identity"] = "different-reviewer"
    assert not validate_signed_independent_verification(record, trust)["valid"]


def test_candidate_and_verifier_must_be_distinct_people():
    record, trust = _fixture()
    record["candidate_author_identity"] = record["verifier_identity"]
    assert not validate_signed_independent_verification(record, trust)["valid"]
