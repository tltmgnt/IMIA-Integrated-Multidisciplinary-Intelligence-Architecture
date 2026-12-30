"""Independent Discovery and Verification Network (IDVN).

Aggregates existing independent implementation, external reproduction, formal
review, and falsification evidence without replacing their source registries.
This is a fail-closed evidence contract: declared identities and attestations
are not authenticated by this module, and no claim is accepted automatically.
"""
from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Mapping, Sequence
from datetime import datetime
from typing import Any

SCHEMA = "imia.independent-discovery-network.v1"
LANES = frozenset({
    "independent_implementation",
    "external_reproduction",
    "formal_proof_review",
    "scientific_falsification",
})
_SHA256 = re.compile(r"^[0-9a-f]{64}$")
_LANE_OUTCOMES = {
    "independent_implementation": {"MATCH", "MISMATCH", "INCONCLUSIVE"},
    "external_reproduction": {"REPRODUCED", "FAILED", "INCONCLUSIVE"},
    "formal_proof_review": {"ACCEPTED", "REJECTED", "REQUEST_CHANGES", "NOT_REVIEWED"},
    "scientific_falsification": {
        "COUNTEREXAMPLE_FOUND", "NO_COUNTEREXAMPLE_WITHIN_SCOPE", "INCONCLUSIVE"
    },
}


def canonical_digest(value: Any) -> str:
    """Return SHA-256 over deterministic JSON; reject non-JSON/NaN values."""
    payload = json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False
    ).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def _aware_timestamp(value: Any) -> bool:
    if not isinstance(value, str) or not value.strip():
        return False
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return False
    return parsed.tzinfo is not None and parsed.utcoffset() is not None


def validate_network_evidence(record: Any, *, claim: Mapping[str, Any]) -> dict[str, Any]:
    """Validate one lane receipt and its declared separation from the origin."""
    errors: list[str] = []
    if not isinstance(record, Mapping):
        return {"valid": False, "errors": ["evidence record must be an object"]}
    item = dict(record)
    if item.get("schema") != SCHEMA:
        errors.append("unsupported evidence schema")
    required = (
        "evidence_id", "claim_id", "lane", "actor_id", "organization_id",
        "implementation_id", "environment_id", "method_id", "scope",
        "source_sha256", "artifact_sha256", "outcome", "executed_at",
    )
    for field in required:
        value = item.get(field)
        if not isinstance(value, str) or not value.strip():
            errors.append(f"{field} must be a nonempty string")
    lane = item.get("lane")
    if not isinstance(lane, str) or lane not in LANES:
        errors.append("lane is not a supported independent verification lane")
    elif not isinstance(item.get("outcome"), str) or item.get("outcome") not in _LANE_OUTCOMES[lane]:
        errors.append(f"outcome is not valid for lane {lane}")
    if item.get("claim_id") != claim.get("claim_id"):
        errors.append("evidence claim_id does not match the frozen claim")
    for field in ("source_sha256", "artifact_sha256"):
        if not isinstance(item.get(field), str) or not _SHA256.fullmatch(item[field]):
            errors.append(f"{field} must be a lowercase SHA-256 digest")
    if not _aware_timestamp(item.get("executed_at")):
        errors.append("executed_at must be timezone-aware ISO-8601")
    if item.get("conflict_reviewed") is not True:
        errors.append("conflict_reviewed must be true")
    if item.get("conflict_found") is not False:
        errors.append("conflict_found must be explicitly false")

    origin = claim.get("origin", {})
    if not isinstance(origin, Mapping):
        origin = {}
    for origin_field in ("origin_actor_id", "origin_organization_id",
                         "origin_implementation_id", "origin_environment_id"):
        if not isinstance(origin.get(origin_field), str) or not origin[origin_field].strip():
            errors.append(f"claim origin must declare {origin_field}")
    if isinstance(item.get("source_sha256"), str) and item.get("source_sha256") != claim.get("source_sha256"):
        errors.append("evidence source_sha256 does not match the frozen claim source")
    separation_fields = {
        "actor_id": "origin_actor_id",
        "organization_id": "origin_organization_id",
        "implementation_id": "origin_implementation_id",
        "environment_id": "origin_environment_id",
    }
    for field, origin_field in separation_fields.items():
        origin_value = origin.get(origin_field)
        value = item.get(field)
        if origin_value and value == origin_value:
            errors.append(f"{field} is not independent of the discovery origin")

    if lane == "external_reproduction":
        if item.get("execution_control") != "REPRODUCER_CONTROLLED":
            errors.append("external reproduction must be controlled by the reproducer")
        if item.get("candidate_artifact_received_before_execution") is not True:
            errors.append("candidate artifact must be received before reproduction")
        if item.get("method_difference") == item.get("method_id"):
            errors.append("external reproduction method must differ from the primary method")
    if lane == "formal_proof_review":
        if item.get("statement_fidelity_reviewed") is not True:
            errors.append("formal review must explicitly review statement fidelity")
        if item.get("assumptions_reviewed") is not True:
            errors.append("formal review must explicitly review assumptions and axioms")
        if item.get("outcome") == "ACCEPTED" and (
            not isinstance(item.get("proof_artifact_sha256"), str)
            or not _SHA256.fullmatch(item["proof_artifact_sha256"])
        ):
            errors.append("accepted formal review requires a proof_artifact_sha256 digest")
        elif item.get("proof_artifact_sha256") is not None and (
            not isinstance(item.get("proof_artifact_sha256"), str)
            or not _SHA256.fullmatch(item["proof_artifact_sha256"])
        ):
            errors.append("proof_artifact_sha256 must be a lowercase SHA-256 digest")
    if lane == "scientific_falsification":
        if not isinstance(item.get("falsification_scope"), str) or not item["falsification_scope"].strip():
            errors.append("falsification_scope must delimit the tested domain")
        if item.get("protocol_digest") is not None and (
            not isinstance(item.get("protocol_digest"), str)
            or not _SHA256.fullmatch(item["protocol_digest"])
        ):
            errors.append("protocol_digest must be a lowercase SHA-256 digest")

    return {"valid": not errors, "errors": errors, "lane": lane}


def assess_discovery_network(
    claim: Mapping[str, Any],
    evidence_records: Sequence[Mapping[str, Any]],
    *,
    required_lanes: Sequence[str],
    human_acceptance: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Assess a frozen claim against independent evidence and human disposition.

    Returns BLOCKED, REJECTED, ELIGIBLE_FOR_HUMAN_ACCEPTANCE, or ACCEPTED.
    ACCEPTED requires a separate human decision bound to the exact evidence
    bundle digest. This function does not authenticate the human or attestations.
    """
    errors: list[str] = []
    if not isinstance(claim, Mapping):
        return _blocked(["claim must be an object"])
    claim_data = dict(claim)
    if not isinstance(claim_data.get("claim_id"), str) or not claim_data["claim_id"].strip():
        errors.append("claim_id must be a nonempty string")
    if not isinstance(claim_data.get("statement"), str) or not claim_data["statement"].strip():
        errors.append("statement must be frozen as a nonempty string")
    if not isinstance(claim_data.get("source_sha256"), str) or not _SHA256.fullmatch(
        claim_data.get("source_sha256", "")
    ):
        errors.append("claim source_sha256 must be a lowercase SHA-256 digest")
    if not isinstance(required_lanes, Sequence) or isinstance(required_lanes, (str, bytes)):
        errors.append("required_lanes must be a sequence")
        required = set()
    else:
        if any(not isinstance(lane, str) for lane in required_lanes):
            errors.append("every required lane must be a string")
            required = set()
        else:
            required = set(required_lanes)
        if not required or not required.issubset(LANES):
            errors.append("required_lanes must be a nonempty subset of supported lanes")
    if not isinstance(evidence_records, Sequence) or isinstance(evidence_records, (str, bytes)):
        errors.append("evidence_records must be a sequence")
        evidence_records = []

    seen_ids: set[str] = set()
    validated: list[dict[str, Any]] = []
    lane_records: dict[str, list[Mapping[str, Any]]] = {}
    for record in evidence_records:
        result = validate_network_evidence(record, claim=claim_data)
        if not result["valid"]:
            evidence_label = record.get("evidence_id", "<unknown>") if isinstance(record, Mapping) else "<unknown>"
            errors.extend(f"{evidence_label}: {e}" for e in result["errors"])
            continue
        evidence_id = record["evidence_id"]
        if evidence_id in seen_ids:
            errors.append(f"duplicate evidence_id: {evidence_id}")
            continue
        seen_ids.add(evidence_id)
        validated.append(dict(record))
        lane_records.setdefault(record["lane"], []).append(record)

    for lane in sorted(required):
        records = lane_records.get(lane, [])
        if not records:
            errors.append(f"missing required evidence lane: {lane}")
            continue
        outcomes = {item["outcome"] for item in records}
        if lane == "independent_implementation":
            if "MISMATCH" in outcomes:
                errors.append("independent implementation produced a counter-result")
            if "INCONCLUSIVE" in outcomes:
                errors.append("independent implementation result is inconclusive")
        if lane == "external_reproduction":
            if "FAILED" in outcomes:
                errors.append("external reproduction failed")
            if "INCONCLUSIVE" in outcomes:
                errors.append("external reproduction is inconclusive")
        if lane == "formal_proof_review":
            if "REJECTED" in outcomes:
                errors.append("formal proof review rejected the proof or statement")
            if "REQUEST_CHANGES" in outcomes or "NOT_REVIEWED" in outcomes:
                errors.append("formal proof review is unresolved")
            if "ACCEPTED" not in outcomes:
                errors.append("no accepted formal proof review")
        if lane == "scientific_falsification":
            if "COUNTEREXAMPLE_FOUND" in outcomes:
                errors.append("scientific falsification found a counterexample")
            if "INCONCLUSIVE" in outcomes:
                errors.append("scientific falsification is inconclusive")

    bundle_payload = sorted(validated, key=lambda item: item["evidence_id"])
    bundle_digest = canonical_digest({
        "schema": SCHEMA, "claim_id": claim_data.get("claim_id"),
        "claim_source_sha256": claim_data.get("source_sha256"),
        "evidence": bundle_payload,
    })
    rejected = any(
        item.get("outcome") in {"MISMATCH", "FAILED", "REJECTED", "COUNTEREXAMPLE_FOUND"}
        for item in validated
    )
    if errors:
        status = "REJECTED" if rejected else "BLOCKED"
    else:
        status = "ELIGIBLE_FOR_HUMAN_ACCEPTANCE"

    decision = human_acceptance
    if status == "ELIGIBLE_FOR_HUMAN_ACCEPTANCE" and isinstance(decision, Mapping):
        if decision.get("decision") == "ACCEPT":
            if decision.get("evidence_bundle_sha256") != bundle_digest:
                errors.append("human acceptance is not bound to the current evidence bundle")
                status = "BLOCKED"
            elif not isinstance(decision.get("reviewer_id"), str) or not decision["reviewer_id"].strip():
                errors.append("human acceptance requires a reviewer_id")
                status = "BLOCKED"
            elif decision.get("reviewer_id") in {
                claim_data.get("origin", {}).get("origin_actor_id")
                if isinstance(claim_data.get("origin"), Mapping) else None,
                *(item.get("actor_id") for item in validated),
            }:
                errors.append("human acceptance reviewer must differ from the discovery origin and all evidence submitters")
                status = "BLOCKED"
            elif decision.get("authorization_basis") != "HUMAN_AUTHORIZED_REVIEW":
                errors.append("human acceptance requires an explicit authorization basis")
                status = "BLOCKED"
            else:
                status = "ACCEPTED"
        elif decision.get("decision") == "REJECT":
            status = "REJECTED"
        else:
            errors.append("human decision must be ACCEPT or REJECT")
            status = "BLOCKED"

    return {
        "schema": SCHEMA, "status": status,
        "claim_id": claim_data.get("claim_id"),
        "required_lanes": sorted(required),
        "satisfied_lanes": sorted(lane_records),
        "evidence_count": len(validated),
        "evidence_bundle_sha256": bundle_digest,
        "errors": errors,
        "claim_accepted": status == "ACCEPTED",
        "independent_reproduction_verified": (
            status == "ACCEPTED" and "external_reproduction" in required
        ),
        "limitations": [
            "Declared identities, organizational separation, execution, and human authority are not authenticated by this validator.",
            "A formal proof review applies only to the exact encoded statement and declared assumptions/axioms.",
            "NO_COUNTEREXAMPLE_WITHIN_SCOPE is bounded negative-search evidence, not proof of universal truth.",
            "A software test or matching implementation output is not scientific or mathematical proof.",
            "Any change to the frozen claim, source, evidence, trust registry, or review policy requires reassessment.",
        ],
    }


def _blocked(errors: list[str]) -> dict[str, Any]:
    return {
        "schema": SCHEMA, "status": "BLOCKED", "errors": errors,
        "claim_accepted": False, "independent_reproduction_verified": False,
    }
