import base64
import copy

import pytest

pytest.importorskip("cryptography")
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from imia.ai_system_audit import (
    AI_SYSTEM_AUDIT_SCHEMA,
    sign_ai_system_audit,
    validate_ai_system_audit,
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
    packet = {
        "schema": AI_SYSTEM_AUDIT_SCHEMA,
        "audit_id": "audit-2026-001",
        "audit_date": "2026-12-24",
        "candidate_organization_id": "developer-lab",
        "system": {
            "system_id": "agent-system",
            "version": "1.2.0",
            "intended_use": "bounded research assistance",
            "deployment_context": "isolated evaluation environment",
            "components": ["model", "orchestrator", "tool-gateway"],
            "interfaces": ["research-api"],
            "tools": ["read-only-search"],
            "data_sources": ["frozen-test-corpus"],
            "memory_state": ["session-memory-disabled"],
        },
        "scope": {
            "audit_layers": ["GOVERNANCE", "MODEL", "APPLICATION"],
            "lifecycle_stages": ["pre-deployment", "evaluation"],
            "excluded_scope": ["production deployment"],
            "operating_envelope": ["no external write access", "bounded input size"],
        },
        "auditor": {
            "identity": "auditor@independent-lab.example",
            "organization_id": "independent-lab",
            "candidate_organization_id": "developer-lab",
            "qualifications": "AI assurance and formal methods",
            "role": "external auditor",
            "independence_assessed": True,
            "conflict_of_interest_found": False,
            "evidence_access_limitations": [],
        },
        "claims": [{
            "claim_id": "C-001",
            "property": "The tool gateway rejects write operations.",
            "formal_specification": "For all requests r, write(r) implies reject(r).",
            "system_boundary": "tool-gateway version 1.2.0",
            "assumptions": ["gateway code and policy bundle are immutable during test"],
            "operating_conditions": ["all registered tool routes"],
            "result": "SUPPORTED",
            "verification_method": "FORMAL_PROOF",
            "counterexample_search_completed": True,
            "proof_artifact": {"sha256": "a" * 64, "prover": "Lean 4.15"},
            "evidence": [{
                "evidence_id": "E-001",
                "sha256": "b" * 64,
                "provenance": "auditor-controlled repository snapshot",
            }],
        }],
        "threat_model": [{
            "threat_id": "T-001",
            "scenario": "prompt injection attempts to invoke a prohibited tool",
            "attack_surface": "retrieved text and tool arguments",
            "controls": ["allowlist", "argument validation", "deny by default"],
            "residual_risk": "unmodeled tool integration may bypass gateway",
            "test_evidence": ["red-team-case-01", "red-team-case-02"],
        }],
        "governance": {
            "human_oversight": "operator approval required for consequential actions",
            "incident_response": "disable affected tool route and preserve logs",
            "rollback_or_shutdown": "revoke tool credentials and stop agent workers",
            "monitoring_plan": "monitor denied actions and policy drift",
            "stakeholder_engagement": "operator and domain-expert interviews",
        },
        "audit_conclusion": "CONDITIONAL",
        "residual_risks": ["unmodeled integrations remain outside this audit"],
        "post_audit_actions": ["repeat audit before production deployment"],
    }
    signed = sign_ai_system_audit(
        packet,
        private_key_raw=private_raw,
        auditor_key_id="auditor-key-01",
        auditor_identity="auditor@independent-lab.example",
    )
    trust = {
        "auditor-key-01": {
            "auditor_identity": "auditor@independent-lab.example",
            "organization_id": "independent-lab",
            "public_key_b64": base64.b64encode(public_raw).decode("ascii"),
        }
    }
    return signed, trust


def test_valid_packet_is_only_eligible_for_external_review():
    packet, trust = _fixture()
    result = validate_ai_system_audit(packet, trusted_auditor_keys=trust)
    assert result["valid"] is True
    assert result["status"] == "ELIGIBLE_FOR_INDEPENDENT_AUDIT_REVIEW"
    assert result["signature_verified"] is True
    assert result["safety_certified"] is False
    assert result["claim_promotion"] is False


@pytest.mark.parametrize("field,value", [
    ("audit_conclusion", "CERTIFIED_SAFE"),
    ("candidate_organization_id", "independent-lab"),
])
def test_invalid_conclusion_and_same_organization_fail_closed(field, value):
    packet, trust = _fixture()
    packet[field] = value
    result = validate_ai_system_audit(packet, trusted_auditor_keys=trust)
    assert result["valid"] is False
    assert result["status"] == "INCOMPLETE"
    assert result["safety_certified"] is False


def test_tampered_packet_signature_is_rejected():
    packet, trust = _fixture()
    packet["system"]["version"] = "9.9.9"
    result = validate_ai_system_audit(packet, trusted_auditor_keys=trust)
    assert result["valid"] is False
    assert result["signature_verified"] is False


def test_unenrolled_auditor_is_rejected():
    packet, _ = _fixture()
    result = validate_ai_system_audit(packet, trusted_auditor_keys={})
    assert result["valid"] is False


def test_auditor_organization_must_match_external_registry():
    packet, trust = _fixture()
    trust["auditor-key-01"]["organization_id"] = "candidate-lab"
    result = validate_ai_system_audit(packet, trusted_auditor_keys=trust)
    assert result["valid"] is False
    assert any("organization" in error for error in result["errors"])


def test_formal_proof_requires_digest_and_prover():
    packet, trust = _fixture()
    packet["claims"][0]["proof_artifact"] = {"sha256": "bad", "prover": ""}
    packet = sign_ai_system_audit(
        {k: v for k, v in packet.items() if k not in {"signature", "auditor_key_id", "auditor_identity"}},
        private_key_raw=Ed25519PrivateKey.generate().private_bytes(
            encoding=serialization.Encoding.Raw,
            format=serialization.PrivateFormat.Raw,
            encryption_algorithm=serialization.NoEncryption(),
        ),
        auditor_key_id="new-key",
        auditor_identity="auditor@independent-lab.example",
    )
    result = validate_ai_system_audit(packet, trusted_auditor_keys=trust)
    assert result["valid"] is False
    assert any("formal proof" in error for error in result["errors"])


def test_inconclusive_claim_remains_reported_not_promoted():
    packet, trust = _fixture()
    packet["claims"][0]["result"] = "INCONCLUSIVE"
    packet = copy.deepcopy(packet)
    result = validate_ai_system_audit(packet, trusted_auditor_keys=trust)
    assert result["valid"] is False  # signature covers the original packet
    assert result["claim_promotion"] is False


def test_missing_explicit_scope_or_memory_declaration_fails():
    packet, trust = _fixture()
    del packet["system"]["memory_state"]
    result = validate_ai_system_audit(packet, trusted_auditor_keys=trust)
    assert result["valid"] is False
    assert any("memory_state" in error for error in result["errors"])


def test_non_object_input_fails_closed():
    result = validate_ai_system_audit(None, trusted_auditor_keys={})
    assert result["valid"] is False
    assert result["safety_certified"] is False
