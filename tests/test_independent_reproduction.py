import base64

import pytest

pytest.importorskip("cryptography")
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from imia.domain_model import VERIFICATION_SCHEMA
from imia.independent_reproduction import (
    INDEPENDENT_REPRODUCTION_PACKET_SCHEMA,
    validate_independent_reproduction_packet,
)
from imia.signed_verification import sign_verification_receipt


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
        "problem_id": "bounded-zeta-case-01",
        "method_id": "eta-partial-sum-v1",
        "candidate_organization_id": "candidate-lab",
        "verifier_organization_id": "external-lab",
        "candidate_source_sha256": "c" * 64,
        "verifier_source_sha256": "d" * 64,
        "dependency_lock_sha256": "e" * 64,
        "execution_environment_sha256": "f" * 64,
        "execution_log_sha256": "1" * 64,
        "execution_control": "VERIFIER_CONTROLLED",
        "candidate_artifact_received_before_execution": True,
        "candidate_artifact_received_at": "2026-12-24T09:00:00Z",
        "execution_started_at": "2026-12-24T10:00:00Z",
        "execution_completed_at": "2026-12-24T10:05:00Z",
        "conflict_of_interest_reviewed": True,
        "conflict_of_interest_found": False,
        "external_review_reference": "review-record-2026-001",
    }
    trust = {
        "external-key-01": {
            "verifier_identity": "reviewer@external-lab.example",
            "public_key_b64": base64.b64encode(public_raw).decode("ascii"),
        }
    }
    registry = {
        "external-key-01": {
            "organization_id": "external-lab",
            "approved_for_reproduction": True,
            "approved_problem_ids": ["bounded-zeta-case-01"],
        }
    }
    signed = sign_verification_receipt(
        packet,
        private_key_raw=private_raw,
        verifier_key_id="external-key-01",
        verifier_identity="reviewer@external-lab.example",
        candidate_author_identity="author@candidate-lab.example",
    )
    return signed, trust, registry


def test_valid_signed_packet_is_only_eligible_for_external_review():
    packet, trust, registry = _fixture()
    result = validate_independent_reproduction_packet(
        packet, trusted_verifier_keys=trust, trusted_reproduction_registry=registry
    )
    assert result["valid"] is True
    assert result["status"] == "ELIGIBLE_FOR_EXTERNAL_REVIEW"
    assert result["signature_verified"] is True
    assert result["independent_reproduction_verified"] is False
    assert result["claim_promotion"] is False


@pytest.mark.parametrize("field,value", [
    ("candidate_organization_id", "external-lab"),
    ("execution_control", "CANDIDATE_CONTROLLED"),
    ("candidate_artifact_received_before_execution", False),
    ("conflict_of_interest_reviewed", False),
    ("conflict_of_interest_found", True),
    ("outcome", "MISMATCH"),
    ("candidate_source_sha256", "bad-digest"),
])
def test_separation_and_provenance_failures_block_eligibility(field, value):
    packet, trust, registry = _fixture()
    packet[field] = value
    result = validate_independent_reproduction_packet(
        packet, trusted_verifier_keys=trust, trusted_reproduction_registry=registry
    )
    assert result["valid"] is False
    assert result["status"] == "INCOMPLETE"
    assert result["claim_promotion"] is False


def test_untrusted_verifier_registry_blocks_eligibility():
    packet, trust, _ = _fixture()
    result = validate_independent_reproduction_packet(
        packet, trusted_verifier_keys=trust, trusted_reproduction_registry={}
    )
    assert result["valid"] is False


def test_registry_scope_must_include_problem():
    packet, trust, registry = _fixture()
    registry["external-key-01"]["approved_problem_ids"] = ["different-problem"]
    result = validate_independent_reproduction_packet(
        packet, trusted_verifier_keys=trust, trusted_reproduction_registry=registry
    )
    assert result["valid"] is False


def test_tampered_signed_provenance_is_rejected():
    packet, trust, registry = _fixture()
    packet["execution_log_sha256"] = "2" * 64
    result = validate_independent_reproduction_packet(
        packet, trusted_verifier_keys=trust, trusted_reproduction_registry=registry
    )
    assert result["valid"] is False
    assert result["signature_verified"] is False


def test_timezone_and_execution_order_are_required():
    packet, trust, registry = _fixture()
    packet["execution_started_at"] = "2026-12-24T10:00:00"
    result = validate_independent_reproduction_packet(
        packet, trusted_verifier_keys=trust, trusted_reproduction_registry=registry
    )
    assert result["valid"] is False
