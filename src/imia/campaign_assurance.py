"""Six-campaign execution contracts and non-certifying assurance gates.

This module validates campaign records; it does not run mathematical research,
authenticate external sources, or certify theorem validity.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any

CAMPAIGN_IDS = (
    "riemann-hypothesis",
    "navier-stokes",
    "yang-mills-mass-gap",
    "hodge-conjecture",
    "birch-swinnerton-dyer",
    "p-vs-np",
)
PREREGISTRATION_FIELDS = (
    "problem_id",
    "target_statement",
    "statement_source",
    "statement_checked_at",
    "assumptions",
    "hypotheses",
    "methods",
    "search_bounds",
    "falsification_tests",
    "known_limitations",
)
FIDELITY_FIELDS = (
    "target_object_mapping",
    "assumption_alignment",
    "invariant_preservation",
    "error_or_convergence_argument",
)


def canonical_digest(value: Any) -> str:
    """Return a deterministic digest for JSON-compatible data (integrity only)."""
    raw = json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def validate_preregistration(record: dict[str, Any]) -> list[str]:
    """Check required campaign preregistration fields without judging their truth."""
    errors: list[str] = []
    if not isinstance(record, dict):
        return ["preregistration must be an object"]
    for field in PREREGISTRATION_FIELDS:
        value = record.get(field)
        if value is None or value == "" or value == [] or value == {}:
            errors.append(f"missing preregistration field: {field}")
    if record.get("problem_id") not in CAMPAIGN_IDS:
        errors.append("problem_id must identify one of the six registered Millennium tracks")
    if not isinstance(record.get("statement_source"), str) or not str(record.get("statement_source", "")).startswith("https://"):
        errors.append("statement_source must be an HTTPS source URL")
    for field in ("assumptions", "hypotheses", "methods", "falsification_tests", "known_limitations"):
        if field in record and not isinstance(record[field], list):
            errors.append(f"{field} must be a list")
    if "search_bounds" in record and not isinstance(record["search_bounds"], dict):
        errors.append("search_bounds must be an object")
    return errors


def validate_execution(record: dict[str, Any]) -> list[str]:
    """Require a retained output, configuration, and reproducibility metadata."""
    errors: list[str] = []
    if not isinstance(record, dict):
        return ["execution must be an object"]
    for field in ("run_id", "started_at", "completed_at", "method", "configuration", "output", "output_digest", "implementation_id", "operator"):
        if record.get(field) in (None, "", {}, []):
            errors.append(f"missing execution field: {field}")
    if record.get("output") is not None and record.get("output_digest"):
        try:
            expected = canonical_digest(record["output"])
            if record["output_digest"] != expected:
                errors.append("output_digest does not match retained output")
        except (TypeError, ValueError):
            errors.append("output must be finite JSON-compatible data")
    return errors


def validate_reproduction(record: dict[str, Any], execution: dict[str, Any]) -> list[str]:
    """Require a separately identified implementation and matching output digest."""
    errors: list[str] = []
    if not isinstance(record, dict):
        return ["independent reproduction record is missing"]
    for field in ("reproduction_id", "reviewer_or_agent", "implementation_id", "executed_at", "output_digest", "method_difference"):
        if record.get(field) in (None, "", {}, []):
            errors.append(f"missing reproduction field: {field}")
    if record.get("implementation_id") == execution.get("implementation_id"):
        errors.append("reproduction implementation must differ from primary implementation")
    if record.get("reviewer_or_agent") == execution.get("operator"):
        errors.append("reproduction operator must differ from primary operator")
    if record.get("output_digest") != execution.get("output_digest"):
        errors.append("reproduction output digest does not match primary output")
    return errors


def validate_fidelity(record: dict[str, Any]) -> list[str]:
    """Require explicit surrogate-to-target arguments; presence is not proof of fidelity."""
    if not isinstance(record, dict):
        return ["target-fidelity assessment is missing"]
    errors = []
    for field in FIDELITY_FIELDS:
        if record.get(field) in (None, "", {}, []):
            errors.append(f"missing fidelity field: {field}")
    if record.get("assessment_status") not in {"EXACT_TARGET_OBJECT", "ARGUED_SURROGATE", "NO_FIDELITY_ARGUMENT"}:
        errors.append("invalid fidelity assessment_status")
    if record.get("assessment_status") == "ARGUED_SURROGATE" and not record.get("human_reviewer"):
        errors.append("surrogate fidelity requires a named human reviewer")
    return errors


def evaluate_campaign(bundle: dict[str, Any]) -> dict[str, Any]:
    """Evaluate completeness gates; never promote a theorem or claim automatically."""
    if not isinstance(bundle, dict):
        raise TypeError("campaign bundle must be an object")
    prereg = bundle.get("preregistration", {})
    execution = bundle.get("execution", {})
    if not isinstance(prereg, dict):
        prereg = {}
    if not isinstance(execution, dict):
        execution = {}
    reproduction = bundle.get("reproduction")
    fidelity = bundle.get("fidelity")
    errors = validate_preregistration(prereg)
    errors.extend(validate_execution(execution))
    errors.extend(validate_reproduction(reproduction, execution))
    errors.extend(validate_fidelity(fidelity))

    if prereg.get("problem_id") not in CAMPAIGN_IDS:
        errors.append("campaign is not mapped to a registered Millennium problem")
    if isinstance(fidelity, dict) and fidelity.get("assessment_status") == "NO_FIDELITY_ARGUMENT":
        errors.append("surrogate-to-target transfer blocked: no fidelity argument")
    review = bundle.get("human_review")
    if not isinstance(review, dict) or not review.get("reviewer") or review.get("decision") not in {"ACCEPT_RECORD", "REJECT_RECORD", "REQUEST_REVISION"}:
        errors.append("independent human review decision is required")
    elif review.get("decision") != "ACCEPT_RECORD":
        errors.append("human review did not accept the campaign record")
    proof = bundle.get("formal_proof")
    proof_status = "NOT_PROVIDED"
    if proof:
        proof_status = "UNVERIFIED"
        if not isinstance(proof, dict):
            errors.append("formal proof record must be an object")
        elif proof.get("compiler_result") != "SUCCESS" or not proof.get("artifact_digest") or not proof.get("statement_fidelity_review"):
            errors.append("formal proof record is incomplete or not successfully compiled")
        else:
            proof_status = "COMPILED_REQUIRES_SEMANTIC_REVIEW"

    state = "REJECTED_OR_INCOMPLETE" if errors else "REPRODUCED_REVIEWED_RECORD"
    if not errors and isinstance(fidelity, dict) and fidelity.get("assessment_status") == "ARGUED_SURROGATE":
        state = "REPRODUCED_SURROGATE_REVIEWED_NOT_TARGET_EVIDENCE"
    return {
        "schema": "imia.campaign.assurance.v1",
        "problem_id": prereg.get("problem_id"),
        "assurance_state": state,
        "errors": errors,
        "proof_artifact_state": proof_status,
        "claim_state_changed": False,
        "solution_claim": False,
        "theorem_resolution": "NOT_ASSESSED",
        "record_digest": canonical_digest({
            "preregistration": prereg,
            "execution": execution,
            "reproduction": reproduction,
            "fidelity": fidelity,
            "human_review": review,
            "formal_proof": proof,
        }),
        "limitations": [
            "Field completeness and digest agreement do not establish source authenticity or mathematical truth.",
            "A distinct implementation identifier is a declared independence boundary, not proof of reviewer independence.",
            "A compiled proof still requires exact statement, axiom, dependency, and domain-expert review.",
            "A surrogate result cannot support the target theorem without a valid fidelity argument.",
        ],
    }
