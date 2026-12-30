"""IDVN adapter for integrity-checked IRRL-Ω independent review dispositions.

This adapter binds each lane receipt to an accepted-as-review IRRL report,
independent audit, governance disposition, exact claim/dossier, and cited
evidence ID. It does not authenticate real-world identities or accept claims.
"""
from __future__ import annotations

from collections.abc import Mapping, Sequence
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
    except (KeyError, ValueError, TypeError) as exc:
        return {"valid": False, "review_id": review_id, "errors": [str(exc)]}

    report = disposition.get("report", {})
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
    cited_ids = {
        evidence
        for finding in report.get("findings", [])
        if isinstance(finding, Mapping)
        for evidence in finding.get("evidence_ids", [])
        if isinstance(evidence, str)
    }
    if evidence_id not in cited_ids:
        errors.append("IRRL report findings do not cite this evidence_id")
    reviewers = {
        disposition.get("reviewer_id"),
        disposition.get("auditor_id"),
        disposition.get("governance_actor"),
    }
    if None in reviewers or len(reviewers) != 3:
        errors.append("IRRL reviewer, auditor, and governance actors must be distinct")
    if origin_actor_id in reviewers:
        errors.append("IRRL reviewer, auditor, or governance actor is the discovery origin")
    if evidence_actor_id in reviewers:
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
    origin = claim.get("origin", {})
    origin_actor_id = origin.get("origin_actor_id", "") if isinstance(origin, Mapping) else ""
    bindings: list[dict[str, Any]] = []
    errors: list[str] = []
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
            claim_id=str(claim.get("claim_id", "")),
            dossier_digest=dossier_digest,
            evidence_id=str(record.get("evidence_id", "")),
            lane=str(record.get("lane", "")),
            origin_actor_id=str(origin_actor_id),
            evidence_actor_id=str(record.get("actor_id", "")),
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
