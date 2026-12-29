"""Tests for the non-promoting cross-module assurance envelope."""
import pytest

from imia.assurance_contract import AssuranceEnvelope, create_envelope, payload_digest


def test_envelope_binds_inputs_outputs_and_is_deterministic():
    first = create_envelope(
        envelope_id="handoff-001",
        module_id="tga-omega",
        contract_version="1.0",
        input_payload={"nodes": ["a", "b"]},
        output_payload={"gaps": ["edge-missing"]},
        evidence_refs=("evidence-001",),
        assumptions=("target graph supplied by caller",),
        limitations=("does not infer causality",),
    )
    second = create_envelope(
        envelope_id="handoff-001",
        module_id="tga-omega",
        contract_version="1.0",
        input_payload={"nodes": ["a", "b"]},
        output_payload={"gaps": ["edge-missing"]},
        evidence_refs=("evidence-001",),
        assumptions=("target graph supplied by caller",),
        limitations=("does not infer causality",),
    )
    assert first.input_digest == payload_digest({"nodes": ["a", "b"]})
    assert first.digest() == second.digest()


def test_payload_digest_changes_when_payload_changes():
    assert payload_digest({"result": 1}) != payload_digest({"result": 2})


def test_invalid_digest_and_unknown_status_are_rejected():
    envelope = AssuranceEnvelope(
        envelope_id="x",
        module_id="module",
        contract_version="1",
        input_digest="not-a-digest",
        output_digest="0" * 64,
        validation_status="TRUSTED",
    )
    assert "input_digest must be a lowercase SHA-256 hex digest" in envelope.validate()
    assert "validation_status is not a supported assurance status" in envelope.validate()
    with pytest.raises(ValueError):
        envelope.digest()


def test_non_finite_metadata_is_rejected():
    with pytest.raises(ValueError, match="finite JSON-compatible"):
        create_envelope(
            envelope_id="x",
            module_id="module",
            contract_version="1",
            input_payload={},
            output_payload={},
            metadata={"score": float("nan")},
        )


def test_validation_status_does_not_authorize_or_promote_claims():
    envelope = create_envelope(
        envelope_id="x",
        module_id="solver",
        contract_version="1",
        input_payload={},
        output_payload={"candidate": 42},
        validation_status="FORMALLY_VERIFIED",
    )
    assert envelope.validation_status == "FORMALLY_VERIFIED"
    assert not hasattr(envelope, "authorize")
    assert not hasattr(envelope, "promote_claim")


def test_unhashable_status_and_non_mapping_metadata_fail_validation():
    envelope = AssuranceEnvelope(
        envelope_id="x",
        module_id="module",
        contract_version="1",
        input_digest="0" * 64,
        output_digest="1" * 64,
        validation_status=["FORMALLY_VERIFIED"],
        metadata=None,
    )
    errors = envelope.validate()
    assert "validation_status is not a supported assurance status" in errors
    assert "metadata must contain finite JSON-compatible values" in errors
