"""IDVN adapter for integrity-checked IRRL-Ω independent review dispositions.

This adapter binds each lane receipt to an accepted-as-review IRRL report,
independent audit, governance disposition, exact claim/dossier, and cited
evidence ID. It does not authenticate real-world identities or accept claims.
"""
from __future__ import annotations

from collections.abc import Mapping, Sequence
import sqlite3
from typing import Any

from .independent_discovery_network import assess_discovery_network


def validate_irrl_review_binding(
    gateway: Any,
    *,
    review_id: str,
    claim_id: str,
    dossier_digest: str,
    evidence_id: str,
    lane: str,
    origin_actor_id: str,
    evidence_actor_id: str,
) -> dict[str, Any]:
    """Require an audited, governance-accepted IRRL report to cover one lane receipt."""
    errors: list[str] = []
    try:
        disposition = gateway.get_review_disposition(review_id)
    except (KeyError, ValueError, TypeError, sqlite3.Error) as exc:
        return {"valid": False, "review_id": review_id, "errors": [str(exc)]}

    if not isinstance(disposition, Mapping):
        return {"valid": False, "review_id": review_id, "errors": ["IRRL disposition must be an object"]}
    report = disposition.get("report", {})
    if not isinstance(report, Mapping):
        return {"valid": False, "review_id": review_id, "errors": ["IRRL report must be an object"]}
    if disposition.get("event_chain_valid") is not True:
        errors.append("IRRL append-only event chain is not verified")
    if disposition.get("claim_promotion") != "NOT_PERMITTED":
        errors.append("IRRL disposition must prohibit claim promotion")
    if disposition.get("review_accepted") is not True:
        errors.append("IRRL report has not passed independent audit and governance acceptance")
    if disposition.get("claim_id") != claim_id:
        errors.append("IRRL report claim_id does not match the frozen claim")
    if disposition.get("dossier_digest") != dossier_digest:
        errors.append("IRRL report is bound to a different dossier digest")
    report_scope = report.get("scope", [])
    if not isinstance(report_scope, list) or lane not in report_scope:
        errors.append("IRRL report scope does not cover the evidence lane")
    findings = report.get("findings", [])
    if not isinstance(findings, list):
        findings = []
        errors.append("IRRL report findings must be a list")
    cited_ids: set[str] = set()
    for finding in findings:
        if not isinstance(finding, Mapping):
            errors.append("IRRL report finding must be an object")
            continue
        evidence_ids = finding.get("evidence_ids", [])
        if not isinstance(evidence_ids, list):
            errors.append("IRRL finding evidence_ids must be a list")
            continue
        cited_ids.update(value for value in evidence_ids if isinstance(value, str))
    if evidence_id not in cited_ids:
        errors.append("IRRL report findings do not cite this evidence_id")
    reviewer_ids = (
        disposition.get("reviewer_id"),
        disposition.get("auditor_id"),
        disposition.get("governance_actor"),
    )
    if any(not isinstance(actor, str) or not actor.strip() for actor in reviewer_ids):
        errors.append("IRRL reviewer, auditor, and governance actors must be nonempty strings")
    elif len(set(reviewer_ids)) != 3:
        errors.append("IRRL reviewer, auditor, and governance actors must be distinct")
    if isinstance(origin_actor_id, str) and origin_actor_id in reviewer_ids:
        errors.append("IRRL reviewer, auditor, or governance actor is the discovery origin")
    if isinstance(evidence_actor_id, str) and evidence_actor_id in reviewer_ids:
        errors.append("IRRL reviewer, auditor, or governance actor submitted the evidence")

    return {
        "valid": not errors,
        "review_id": review_id,
        "report_digest": disposition.get("report_digest"),
        "reviewer_id": disposition.get("reviewer_id"),
        "auditor_id": disposition.get("auditor_id"),
        "governance_actor": disposition.get("governance_actor"),
        "audit_outcome": disposition.get("audit_outcome"),
        "governance_decision": disposition.get("governance_decision"),
        "event_chain_valid": disposition.get("event_chain_valid") is True,
        "claim_promotion": "NOT_PERMITTED",
        "identity_authenticated": False,
        "organizational_independence_authenticated": False,
        "errors": errors,
    }


def assess_discovery_network_with_irrl(
    claim: Mapping[str, Any],
    evidence_records: Sequence[Mapping[str, Any]],
    *,
    required_lanes: Sequence[str],
    gateway: Any,
    dossier_digest: str,
    human_acceptance: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Assess IDVN evidence only after binding every receipt to accepted IRRL review.

    Every evidence record must carry irrl_review_id. The linked IRRL report must
    be accepted as a review (not as a claim), cite the evidence ID, cover the
    receipt's lane, and match the exact claim and dossier digest.
    """
    if not isinstance(claim, Mapping):
        return {
            "status": "BLOCKED", "claim_accepted": False,
            "errors": ["claim must be an object"], "irrl_review_bindings": [],
        }
    errors: list[str] = []
    origin = claim.get("origin", {})
    origin_actor_id = origin.get("origin_actor_id") if isinstance(origin, Mapping) else None
    if not isinstance(origin_actor_id, str) or not origin_actor_id.strip():
        errors.append("claim origin_actor_id must be a nonempty string")
    bindings: list[dict[str, Any]] = []
    if not isinstance(evidence_records, Sequence) or isinstance(evidence_records, (str, bytes)):
        evidence_sequence: Sequence[Mapping[str, Any]] = ()
        errors.append("evidence_records must be a sequence of evidence objects")
    else:
        evidence_sequence = evidence_records
    for record in evidence_sequence:
        if not isinstance(record, Mapping):
            errors.append("evidence record must be an object before IRRL binding")
            continue
        review_id = record.get("irrl_review_id")
        if not isinstance(review_id, str) or not review_id.strip():
            errors.append(f"{record.get('evidence_id', '<unknown>')}: missing irrl_review_id")
            continue
        binding = validate_irrl_review_binding(
            gateway,
            review_id=review_id,
            claim_id=claim.get("claim_id") if isinstance(claim.get("claim_id"), str) else "",
            dossier_digest=dossier_digest,
            evidence_id=record.get("evidence_id") if isinstance(record.get("evidence_id"), str) else "",
            lane=record.get("lane") if isinstance(record.get("lane"), str) else "",
            origin_actor_id=origin_actor_id if isinstance(origin_actor_id, str) else "",
            evidence_actor_id=record.get("actor_id") if isinstance(record.get("actor_id"), str) else "",
        )
        bindings.append(binding)
        if not binding["valid"]:
            errors.extend(f"{review_id}: {error}" for error in binding["errors"])

    assessment = assess_discovery_network(
        claim,
        evidence_records,
        required_lanes=required_lanes,
        human_acceptance=human_acceptance,
    )
    assessment["irrl_review_bindings"] = bindings
    assessment["irrl_review_binding_valid"] = bool(evidence_sequence) and not errors and len(bindings) == len(evidence_sequence)
    if errors:
        assessment["errors"].extend(errors)
        if assessment.get("status") != "REJECTED":
            assessment["status"] = "BLOCKED"
        assessment["claim_accepted"] = False
        assessment["independent_reproduction_verified"] = False
    assessment.setdefault("limitations", []).extend([
        "IRRL acceptance is acceptance of a review artifact, not acceptance of the scientific claim.",
        "IRRL reviewer identities and organizational independence remain externally unauthenticated.",
    ])
    return assessment


def validate_signed_implementation_receipt(
    claim: Mapping[str, Any],
    evidence: Mapping[str, Any],
    *,
    signed_receipt: Mapping[str, Any],
    trusted_public_keys: Mapping[str, bytes],
) -> dict[str, Any]:
    """Verify a signed independent-implementation receipt against IDVN claim/evidence.

    This authenticates the receipt to a caller-supplied Ed25519 key and binds
    its run, theorem, candidate, output, verifier, implementation, and
    environment declarations. It does not observe execution or prove truth.
    """
    from .independent_verifier_receipt import validate_signed_verifier_receipt

    if not all(isinstance(value, Mapping) for value in (claim, evidence, signed_receipt, trusted_public_keys)):
        return {"valid": False, "status": "BLOCKED", "errors": ["claim, evidence, signed receipt, and trust keys must be objects"]}
    errors: list[str] = []
    if evidence.get("lane") != "independent_implementation":
        errors.append("signed verifier receipt is only valid for the independent_implementation lane")
    origin = claim.get("origin", {})
    if not isinstance(origin, Mapping):
        origin = {}
    expected = {
        "run_id": evidence.get("run_id"),
        "candidate_digest": evidence.get("candidate_digest"),
        "theorem_digest": claim.get("source_sha256"),
        "output_digest": evidence.get("artifact_sha256"),
    }
    producer = {
        "operator_id": origin.get("origin_actor_id"),
        "implementation_id": origin.get("origin_implementation_id"),
        "environment_id": origin.get("origin_environment_id"),
    }
    if not isinstance(evidence.get("actor_id"), str) or (
        signed_receipt.get("verifier_id") != evidence.get("actor_id")
    ):
        errors.append("signed receipt verifier_id does not match the IDVN evidence actor_id")
    if signed_receipt.get("receipt_id") != evidence.get("evidence_id"):
        errors.append("signed receipt receipt_id does not match the IDVN evidence_id")
    try:
        result = validate_signed_verifier_receipt(
            dict(signed_receipt),
            trusted_public_keys=dict(trusted_public_keys),
            expected=expected,
            producer=producer,
        )
    except (TypeError, ValueError) as exc:
        return {"valid": False, "status": "BLOCKED", "errors": [str(exc)]}
    if result.get("status") != "SIGNED_RECEIPT_VALID":
        errors.extend(result.get("errors", ["signed verifier receipt did not validate"]))
    if errors:
        return {
            "valid": False, "status": "BLOCKED", "errors": errors,
            "signature_valid": result.get("signature_valid", False),
            "theorem_verified": False, "claim_promotion": False,
        }
    return {
        "valid": True,
        "status": "SIGNED_IMPLEMENTATION_RECEIPT_VALID",
        "receipt_id": result.get("receipt_id"),
        "receipt_digest": result.get("receipt_digest"),
        "verifier_id": result.get("verifier_id"),
        "implementation_id": result.get("implementation_id"),
        "environment_id": result.get("environment_id"),
        "signature_valid": True,
        "bindings_valid": True,
        "declared_separation_valid": True,
        "execution_observed_by_validator": False,
        "theorem_verified": False,
        "claim_promotion": False,
        "limitations": result.get("limitations", []),
    }


def assess_discovery_network_with_trusted_authorities(
    claim: Mapping[str, Any],
    evidence_records: Sequence[Mapping[str, Any]],
    *,
    required_lanes: Sequence[str],
    gateway: Any,
    dossier_digest: str,
    trusted_public_keys: Mapping[str, bytes],
    trusted_reproduction_verifier_keys: Mapping[str, Mapping[str, str]] | None = None,
    trusted_reproduction_registry: Mapping[str, Mapping[str, Any]] | None = None,
    human_acceptance: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Run IDVN with IRRL review binding and signed receipts for implementation evidence.

    Every independent_implementation record must include a signed_receipt.
    Every external_reproduction record must include a signed reproduction
    packet and both external trust registries. The two lanes are verified
    separately; one cannot satisfy the other's requirements.
    """
    assessment = assess_discovery_network_with_irrl(
        claim,
        evidence_records,
        required_lanes=required_lanes,
        gateway=gateway,
        dossier_digest=dossier_digest,
        human_acceptance=human_acceptance,
    )
    receipt_results: list[dict[str, Any]] = []
    reproduction_results: list[dict[str, Any]] = []
    errors: list[str] = []
    if not isinstance(evidence_records, Sequence) or isinstance(evidence_records, (str, bytes)):
        evidence_sequence: Sequence[Mapping[str, Any]] = ()
        errors.append("evidence_records must be a sequence")
    else:
        evidence_sequence = evidence_records
    for record in evidence_sequence:
        if not isinstance(record, Mapping):
            continue
        if record.get("lane") == "external_reproduction":
            packet = record.get("reproduction_packet")
            if not isinstance(packet, Mapping):
                errors.append(f"{record.get('evidence_id', '<unknown>')}: missing reproduction_packet")
                continue
            if trusted_reproduction_verifier_keys is None or trusted_reproduction_registry is None:
                errors.append("external reproduction requires caller-supplied verifier keys and reproduction registry")
                continue
            try:
                reproduction_result = validate_external_reproduction_binding(
                    claim,
                    record,
                    packet=packet,
                    trusted_verifier_keys=trusted_reproduction_verifier_keys,
                    trusted_reproduction_registry=trusted_reproduction_registry,
                )
            except (TypeError, ValueError) as exc:
                reproduction_result = {"valid": False, "status": "BLOCKED", "errors": [str(exc)]}
            reproduction_result["evidence_id"] = record.get("evidence_id")
            reproduction_results.append(reproduction_result)
            if reproduction_result.get("valid") is not True:
                errors.extend(
                    f"{record.get('evidence_id', '<unknown>')}: {error}"
                    for error in reproduction_result.get("errors", ["external reproduction packet invalid"])
                )
            continue
        if record.get("lane") != "independent_implementation":
            continue
        signed_receipt = record.get("signed_receipt")
        if not isinstance(signed_receipt, Mapping):
            errors.append(f"{record.get('evidence_id', '<unknown>')}: missing signed_receipt")
            continue
        try:
            result = validate_signed_implementation_receipt(
                claim,
                record,
                signed_receipt=signed_receipt,
                trusted_public_keys=trusted_public_keys,
            )
        except (AttributeError, KeyError, TypeError, ValueError) as exc:
            result = {"valid": False, "status": "BLOCKED", "errors": [str(exc)]}
        receipt_results.append(result)
        if result.get("valid") is not True:
            errors.extend(
                f"{record.get('evidence_id', '<unknown>')}: {error}"
                for error in result.get("errors", ["signed implementation receipt invalid"])
            )
    assessment["signed_implementation_receipts"] = receipt_results
    assessment["external_reproduction_packets"] = reproduction_results
    implementation_errors = [
        error for error in errors
        if "signed_receipt" in error or "implementation receipt" in error
    ]
    reproduction_errors = [
        error for error in errors
        if "reproduction" in error or "reproduction_packet" in error
    ]
    assessment["signed_implementation_receipts_valid"] = (
        not implementation_errors
        and all(
            record.get("lane") != "independent_implementation"
            or any(
                result.get("valid") is True
                and result.get("receipt_id") == record.get("evidence_id")
                for result in receipt_results
            )
            for record in evidence_sequence
            if isinstance(record, Mapping)
        )
    )
    assessment["external_reproduction_packets_valid"] = (
        not reproduction_errors
        and all(
            record.get("lane") != "external_reproduction"
            or any(
                result.get("valid") is True
                and result.get("evidence_id") == record.get("evidence_id")
                for result in reproduction_results
            )
            for record in evidence_sequence
            if isinstance(record, Mapping)
        )
    )
    if errors:
        assessment["errors"].extend(errors)
        if assessment.get("status") != "REJECTED":
            assessment["status"] = "BLOCKED"
        assessment["claim_accepted"] = False
    return assessment


def validate_external_reproduction_binding(
    claim: Mapping[str, Any],
    evidence: Mapping[str, Any],
    *,
    packet: Mapping[str, Any],
    trusted_verifier_keys: Mapping[str, Mapping[str, str]],
    trusted_reproduction_registry: Mapping[str, Mapping[str, Any]],
) -> dict[str, Any]:
    """Validate a signed external reproduction packet against one IDVN receipt."""
    from .independent_reproduction import validate_independent_reproduction_packet

    if not all(isinstance(value, Mapping) for value in (
        claim, evidence, packet, trusted_verifier_keys, trusted_reproduction_registry
    )):
        return {"valid": False, "status": "BLOCKED", "errors": ["claim, evidence, packet, and trust registries must be objects"]}
    errors: list[str] = []
    origin = claim.get("origin", {})
    if not isinstance(origin, Mapping):
        origin = {}
    if evidence.get("lane") != "external_reproduction":
        errors.append("external reproduction packet is only valid for the external_reproduction lane")
    bindings = {
        "problem_id": claim.get("claim_id"),
        "method_id": evidence.get("method_id"),
        "candidate_organization_id": origin.get("origin_organization_id"),
        "verifier_organization_id": evidence.get("organization_id"),
        "candidate_source_sha256": claim.get("source_sha256"),
        "verifier_source_sha256": evidence.get("implementation_source_sha256"),
        "dependency_lock_sha256": evidence.get("dependency_lock_sha256"),
        "execution_environment_sha256": evidence.get("environment_sha256"),
        "execution_log_sha256": evidence.get("artifact_sha256"),
        "external_review_reference": evidence.get("irrl_review_id"),
    }
    for field, expected_value in bindings.items():
        if not isinstance(expected_value, str) or not expected_value.strip():
            errors.append(f"IDVN evidence is missing binding source for {field}")
        elif packet.get(field) != expected_value:
            errors.append(f"external reproduction {field} does not match IDVN claim/evidence")
    if packet.get("verifier_identity") != evidence.get("actor_id"):
        errors.append("external reproduction verifier_identity does not match evidence actor_id")
    if packet.get("candidate_author_identity") != origin.get("origin_actor_id"):
        errors.append("external reproduction candidate author does not match discovery origin")
    try:
        result = validate_independent_reproduction_packet(
            dict(packet),
            trusted_verifier_keys=dict(trusted_verifier_keys),
            trusted_reproduction_registry=dict(trusted_reproduction_registry),
        )
    except (TypeError, ValueError) as exc:
        return {"valid": False, "status": "BLOCKED", "errors": [str(exc)]}
    if result.get("valid") is not True:
        errors.extend(result.get("errors", ["external reproduction packet is not eligible"]))
    if errors:
        return {
            "valid": False, "status": "BLOCKED", "errors": errors,
            "signature_verified": result.get("signature_verified", False),
            "independent_reproduction_verified": False,
            "claim_promotion": False,
        }
    return {
        "valid": True,
        "status": "ELIGIBLE_FOR_EXTERNAL_REVIEW",
        "signature_verified": result.get("signature_verified") is True,
        "trusted_verifier_enrollment_verified": result.get("trusted_verifier_enrollment_verified") is True,
        "independent_reproduction_verified": False,
        "claim_promotion": False,
        "limitations": result.get("limitations", []),
    }
