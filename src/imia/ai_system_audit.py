"""Claim-scoped, signed AI-system audit packet validation.

This module authenticates an audit packet to an externally enrolled auditor key
and checks evidence, scope, formal-claim, threat-model, and governance metadata.
It does not itself prove that the audit was competently performed or that an AI
system is safe. External review of auditor independence, evidence, and findings
remains mandatory.
"""
from __future__ import annotations

import base64
import json
import re
from collections.abc import Mapping
from typing import Any

AI_SYSTEM_AUDIT_SCHEMA = "imia.ai-system-audit/1.0"
_SHA256 = re.compile(r"^[0-9a-f]{64}$")
_AUDIT_LAYERS = {"GOVERNANCE", "MODEL", "APPLICATION"}
_CLAIM_RESULTS = {"SUPPORTED", "REFUTED", "INCONCLUSIVE"}
_AUDIT_CONCLUSIONS = {"PASS_WITHIN_SCOPE", "CONDITIONAL", "FAIL", "INCONCLUSIVE"}


def canonical_ai_audit_payload(packet: Mapping[str, Any]) -> bytes:
    """Return deterministic JSON bytes excluding the detached signature."""
    payload = {key: value for key, value in packet.items() if key != "signature"}
    return json.dumps(
        payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
        allow_nan=False,
    ).encode("utf-8")


def sign_ai_system_audit(
    packet: Mapping[str, Any],
    *,
    private_key_raw: bytes,
    auditor_key_id: str,
    auditor_identity: str,
) -> dict[str, Any]:
    """Sign an audit packet using a raw Ed25519 key held by the auditor."""
    try:
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    except ImportError as exc:
        raise RuntimeError("cryptography is required for signed AI audit packets") from exc
    if not isinstance(auditor_key_id, str) or not auditor_key_id.strip():
        raise ValueError("auditor_key_id is required")
    if not isinstance(auditor_identity, str) or not auditor_identity.strip():
        raise ValueError("auditor_identity is required")
    signed = dict(packet)
    signed.pop("signature", None)
    signed["auditor_key_id"] = auditor_key_id
    signed["auditor_identity"] = auditor_identity
    signature = Ed25519PrivateKey.from_private_bytes(private_key_raw).sign(
        canonical_ai_audit_payload(signed)
    )
    signed["signature"] = base64.b64encode(signature).decode("ascii")
    return signed


def validate_ai_system_audit(
    packet: Mapping[str, Any],
    *,
    trusted_auditor_keys: Mapping[str, Mapping[str, str]],
) -> dict[str, Any]:
    """Fail-closed structural and signature gate for an external AI audit packet.

    A successful result is ELIGIBLE_FOR_INDEPENDENT_AUDIT_REVIEW only. It is
    never an AI safety certification or a determination that a claim is true.
    """
    errors: list[str] = []
    if not isinstance(packet, Mapping):
        return {
            "valid": False, "status": "INCOMPLETE", "errors": ["packet must be an object"],
            "safety_certified": False, "claim_promotion": False,
        }
    record = dict(packet)
    if record.get("schema") != AI_SYSTEM_AUDIT_SCHEMA:
        errors.append("unsupported AI system audit schema")

    for field in ("audit_id", "audit_date", "candidate_organization_id"):
        value = record.get(field)
        if not isinstance(value, str) or not value.strip():
            errors.append(f"{field} must be a non-empty string")

    system = record.get("system")
    if not isinstance(system, Mapping):
        errors.append("system must be an object")
        system = {}
    for field in ("system_id", "version", "intended_use", "deployment_context"):
        value = system.get(field)
        if not isinstance(value, str) or not value.strip():
            errors.append(f"system.{field} must be a non-empty string")
    for field in ("components", "interfaces", "tools", "data_sources", "memory_state"):
        if field not in system:
            errors.append(f"system.{field} must be explicitly declared, including an empty list when absent")

    scope = record.get("scope")
    if not isinstance(scope, Mapping):
        errors.append("scope must be an object")
        scope = {}
    layers = scope.get("audit_layers")
    if not isinstance(layers, list) or not layers or any(x not in _AUDIT_LAYERS for x in layers):
        errors.append("scope.audit_layers must contain GOVERNANCE, MODEL, and/or APPLICATION")
    for field in ("lifecycle_stages", "excluded_scope", "operating_envelope"):
        value = scope.get(field)
        if not isinstance(value, list) or not all(isinstance(x, str) and x.strip() for x in value):
            errors.append(f"scope.{field} must be a list of non-empty strings")

    auditor = record.get("auditor")
    if not isinstance(auditor, Mapping):
        errors.append("auditor must be an object")
        auditor = {}
    for field in ("identity", "organization_id", "qualifications", "role"):
        value = auditor.get(field)
        if not isinstance(value, str) or not value.strip():
            errors.append(f"auditor.{field} must be a non-empty string")
    if auditor.get("independence_assessed") is not True:
        errors.append("auditor.independence_assessed must be true")
    if auditor.get("conflict_of_interest_found") is not False:
        errors.append("auditor.conflict_of_interest_found must be explicitly false")
    if auditor.get("evidence_access_limitations") is None:
        errors.append("auditor.evidence_access_limitations must be explicitly declared")
    if auditor.get("candidate_organization_id") != record.get("candidate_organization_id"):
        errors.append("auditor candidate_organization_id must match the audited system's candidate organization")
    if auditor.get("candidate_organization_id") == auditor.get("organization_id"):
        errors.append("auditor and candidate organizations must differ")
    if record.get("auditor_identity") != auditor.get("identity"):
        errors.append("signed auditor_identity must match auditor.identity")

    claims = record.get("claims")
    if not isinstance(claims, list) or not claims:
        errors.append("claims must be a non-empty list")
        claims = []
    seen_claim_ids: set[str] = set()
    for index, claim in enumerate(claims):
        if not isinstance(claim, Mapping):
            errors.append(f"claims[{index}] must be an object")
            continue
        claim_id = claim.get("claim_id")
        if not isinstance(claim_id, str) or not claim_id.strip():
            errors.append(f"claims[{index}].claim_id is required")
        elif claim_id in seen_claim_ids:
            errors.append(f"duplicate claim_id: {claim_id}")
        else:
            seen_claim_ids.add(claim_id)
        for field in ("property", "formal_specification", "system_boundary", "assumptions", "operating_conditions"):
            value = claim.get(field)
            if field in ("assumptions", "operating_conditions"):
                if not isinstance(value, list) or not all(isinstance(x, str) and x.strip() for x in value):
                    errors.append(f"claims[{index}].{field} must be a list of non-empty strings")
            elif not isinstance(value, str) or not value.strip():
                errors.append(f"claims[{index}].{field} must be a non-empty string")
        if claim.get("result") not in _CLAIM_RESULTS:
            errors.append(f"claims[{index}].result must be SUPPORTED, REFUTED, or INCONCLUSIVE")
        if claim.get("verification_method") not in {"FORMAL_PROOF", "EMPIRICAL_TEST", "RED_TEAM", "DOCUMENTARY", "MIXED"}:
            errors.append(f"claims[{index}].verification_method is invalid")
        if claim.get("counterexample_search_completed") is not True:
            errors.append(f"claims[{index}].counterexample_search_completed must be true")
        evidence = claim.get("evidence")
        if not isinstance(evidence, list) or not evidence:
            errors.append(f"claims[{index}].evidence must be a non-empty list")
        else:
            for evidence_index, item in enumerate(evidence):
                if not isinstance(item, Mapping):
                    errors.append(f"claims[{index}].evidence[{evidence_index}] must be an object")
                    continue
                if not isinstance(item.get("evidence_id"), str) or not item["evidence_id"].strip():
                    errors.append(f"claims[{index}].evidence[{evidence_index}].evidence_id is required")
                digest = item.get("sha256")
                if not isinstance(digest, str) or not _SHA256.fullmatch(digest):
                    errors.append(f"claims[{index}].evidence[{evidence_index}].sha256 must be a lowercase SHA-256 digest")
                if not isinstance(item.get("provenance"), str) or not item["provenance"].strip():
                    errors.append(f"claims[{index}].evidence[{evidence_index}].provenance is required")
        if claim.get("verification_method") == "FORMAL_PROOF":
            proof = claim.get("proof_artifact")
            if not isinstance(proof, Mapping) or not isinstance(proof.get("sha256"), str) or not _SHA256.fullmatch(proof["sha256"]):
                errors.append(f"claims[{index}] formal proof requires a content-addressed proof_artifact")
            if not isinstance(proof, Mapping) or not isinstance(proof.get("prover"), str) or not proof["prover"].strip():
                errors.append(f"claims[{index}] formal proof requires a named prover and version")

    threats = record.get("threat_model")
    if not isinstance(threats, list) or not threats:
        errors.append("threat_model must be a non-empty list")
        threats = []
    for index, threat in enumerate(threats):
        if not isinstance(threat, Mapping):
            errors.append(f"threat_model[{index}] must be an object")
            continue
        for field in ("threat_id", "scenario", "attack_surface", "controls", "residual_risk", "test_evidence"):
            value = threat.get(field)
            if isinstance(value, str):
                if not value.strip():
                    errors.append(f"threat_model[{index}].{field} must not be empty")
            elif isinstance(value, list):
                if not all(isinstance(x, str) and x.strip() for x in value):
                    errors.append(f"threat_model[{index}].{field} must contain non-empty strings")
            else:
                errors.append(f"threat_model[{index}].{field} must be a string or list")

    governance = record.get("governance")
    if not isinstance(governance, Mapping):
        errors.append("governance must be an object")
        governance = {}
    for field in ("human_oversight", "incident_response", "rollback_or_shutdown", "monitoring_plan", "stakeholder_engagement"):
        value = governance.get(field)
        if not isinstance(value, str) or not value.strip():
            errors.append(f"governance.{field} must be a non-empty string")

    conclusion = record.get("audit_conclusion")
    if conclusion not in _AUDIT_CONCLUSIONS:
        errors.append("audit_conclusion must be PASS_WITHIN_SCOPE, CONDITIONAL, FAIL, or INCONCLUSIVE")
    if record.get("residual_risks") is None:
        errors.append("residual_risks must be explicitly declared")
    if record.get("post_audit_actions") is None:
        errors.append("post_audit_actions must be explicitly declared")

    key_id = record.get("auditor_key_id")
    signature_text = record.get("signature")
    trust_entry = trusted_auditor_keys.get(key_id) if isinstance(key_id, str) else None
    signature_verified = False
    if not isinstance(trust_entry, Mapping):
        errors.append("auditor_key_id is not present in the external trusted-auditor registry")
    elif trust_entry.get("auditor_identity") != auditor.get("identity"):
        errors.append("auditor identity does not match the external trusted-auditor registry")
    elif trust_entry.get("organization_id") != auditor.get("organization_id"):
        errors.append("auditor organization does not match the external trusted-auditor registry")
    elif not isinstance(trust_entry.get("public_key_b64"), str) or not isinstance(signature_text, str):
        errors.append("trusted auditor public key and packet signature are required")
    else:
        try:
            from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
            public_key = Ed25519PublicKey.from_public_bytes(
                base64.b64decode(trust_entry["public_key_b64"], validate=True)
            )
            public_key.verify(
                base64.b64decode(signature_text, validate=True),
                canonical_ai_audit_payload(record),
            )
            signature_verified = True
        except ImportError:
            errors.append("cryptography is required to verify signed AI audit packets")
        except Exception:
            errors.append("AI audit packet signature is invalid")

    valid = not errors
    return {
        "valid": valid,
        "status": "ELIGIBLE_FOR_INDEPENDENT_AUDIT_REVIEW" if valid else "INCOMPLETE",
        "errors": errors,
        "signature_verified": signature_verified,
        "auditor_registry_verified": (
            isinstance(trust_entry, Mapping)
            and trust_entry.get("auditor_identity") == auditor.get("identity")
            and trust_entry.get("organization_id") == auditor.get("organization_id")
        ),
        "audit_conclusion_reported": conclusion if conclusion in _AUDIT_CONCLUSIONS else None,
        "safety_certified": False,
        "claim_promotion": False,
        "requires_human_external_review": True,
        "limitations": [
            "A signature authenticates the packet to an enrolled key; it does not establish auditor competence, independence, or truth.",
            "A formal proof establishes only its encoded property under its assumptions and modeled boundary.",
            "Testing and red-teaming sample behaviors; they do not prove the absence of all failures.",
            "The audit conclusion is reported by the auditor and is not independently adjudicated by this validator.",
            "No status produced by this function is an AI safety certification.",
        ],
    }
