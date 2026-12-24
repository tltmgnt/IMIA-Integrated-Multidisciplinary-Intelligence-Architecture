"""Campaign-pipeline integration with tamper-evident evidence checks.

Digests detect accidental or post-hoc modification relative to retained
records; they do not authenticate authorship, source truth, or mathematical
validity.
"""
from __future__ import annotations

from typing import Any

from imia.domain_model import (
    VERIFICATION_SCHEMA,
    contract_to_dict,
    get_domain_contract,
    validate_independent_verification,
    validate_model_submission,
)
from imia.campaign_assurance import canonical_digest

EVIDENCE_SCHEMA = "imia.campaign.evidence-envelope/2"


def attach_domain_evidence(campaign: dict[str, Any], environment: dict[str, Any]) -> dict[str, Any]:
    """Return a campaign record with a validated smoke-test model and digests."""
    if not isinstance(campaign, dict) or campaign.get("problem_id") is None:
        raise ValueError("campaign must include problem_id")
    if not isinstance(environment, dict):
        raise ValueError("environment must be an object")
    problem_id = campaign["problem_id"]
    contract = get_domain_contract(problem_id)
    probe = campaign.get("probe")
    if not isinstance(probe, dict) or "scope" not in probe or "output" not in probe:
        raise ValueError("campaign probe must retain scope and output")

    model = {
        "problem_id": problem_id,
        "contract_version": contract.version,
        "experiment_class": "SMOKE_TEST_ONLY",
        "target_statement": contract.target_statement,
        "model_scope": probe["scope"],
        "assumptions": list(contract.assumptions),
        "components": {},
        "smoke_test_scope": probe["scope"],
    }
    errors = validate_model_submission(model)
    if errors:
        raise ValueError("campaign model rejected: " + "; ".join(errors))

    frozen_input = campaign.get("inputs", {
        "problem_id": problem_id,
        "probe_scope": probe["scope"],
    })
    evidence = {
        "schema": EVIDENCE_SCHEMA,
        "frozen_input": frozen_input,
        "frozen_input_sha256": canonical_digest(frozen_input),
        "output_sha256": canonical_digest(probe["output"]),
        "environment": environment,
        "environment_sha256": canonical_digest(environment),
        "probe_check": probe.get("check"),
        "same_runtime_replay": bool(campaign.get("same_runtime_replay")),
    }
    verifier = {
        "schema": VERIFICATION_SCHEMA,
        "status": "NOT_RUN",
        "verification_mode": "NOT_PROVIDED",
        "reason": "No independent implementation or separately authored verifier was executed.",
        "claim_promotion": False,
    }
    result = dict(campaign)
    result["domain_model_contract"] = contract_to_dict(contract)
    result["model_submission"] = model
    result["model_validation"] = {
        "valid": True, "errors": [], "classification": "SMOKE_TEST_ONLY"
    }
    result["evidence_envelope"] = evidence
    result["independent_verification_record"] = verifier
    result["assurance"] = "BLOCKED"
    result["solution_claim"] = False
    return result


def validate_campaign_evidence(campaign: dict[str, Any]) -> dict[str, Any]:
    """Recompute retained evidence digests and reject post-record mutation."""
    errors: list[str] = []
    if not isinstance(campaign, dict):
        return {"valid": False, "errors": ["campaign must be an object"]}
    probe = campaign.get("probe")
    envelope = campaign.get("evidence_envelope")
    if not isinstance(probe, dict) or not isinstance(envelope, dict):
        return {"valid": False, "errors": ["probe or evidence envelope missing"]}
    if envelope.get("schema") != EVIDENCE_SCHEMA:
        errors.append("unsupported evidence envelope schema")
    frozen_input = envelope.get("frozen_input")
    environment = envelope.get("environment")
    if not isinstance(frozen_input, dict):
        errors.append("frozen_input must be retained as an object")
    elif canonical_digest(frozen_input) != envelope.get("frozen_input_sha256"):
        errors.append("frozen_input_sha256 mismatch")
    if not isinstance(environment, dict):
        errors.append("environment must be retained as an object")
    elif canonical_digest(environment) != envelope.get("environment_sha256"):
        errors.append("environment_sha256 mismatch")
    if "output" not in probe:
        errors.append("probe output missing")
    else:
        try:
            if canonical_digest(probe["output"]) != envelope.get("output_sha256"):
                errors.append("output_sha256 mismatch")
        except (TypeError, ValueError):
            errors.append("probe output is not finite JSON-compatible data")
    return {"valid": not errors, "errors": errors}


def validate_verifier_for_dashboard(campaign: dict[str, Any]) -> dict[str, Any]:
    """A self-attested verifier is only a candidate until external review."""
    record = campaign.get("independent_verification_record", {})
    structural = validate_independent_verification(record)
    envelope = campaign.get("evidence_envelope", {})
    errors = list(structural["errors"])
    if record.get("frozen_input_sha256") != envelope.get("frozen_input_sha256"):
        errors.append("verifier frozen-input digest does not match campaign evidence")
    if record.get("candidate_output_sha256") != envelope.get("output_sha256"):
        errors.append("verifier candidate-output digest does not match campaign evidence")
    authors_present = all(
        isinstance(record.get(field), str) and record[field].strip()
        for field in ("candidate_author_id", "verifier_author_id")
    )
    if not authors_present:
        errors.append("candidate_author_id and verifier_author_id are required")
    elif record.get("candidate_author_id") == record.get("verifier_author_id"):
        errors.append("candidate and verifier authors must differ")
    review = campaign.get("independence_review")
    review_valid = (
        isinstance(review, dict)
        and review.get("decision") == "ACCEPT_INDEPENDENCE"
        and isinstance(review.get("reviewer_id"), str)
        and bool(review["reviewer_id"].strip())
        and authors_present
        and review.get("reviewer_id") not in {
            record.get("candidate_author_id"), record.get("verifier_author_id")
        }
    )
    candidate_valid = structural["valid"] and not errors
    return {
        "valid_candidate": candidate_valid,
        "externally_reviewed": bool(candidate_valid and review_valid),
        "errors": errors,
    }


def campaign_pipeline_dashboard(campaigns: list[dict[str, Any]]) -> dict[str, Any]:
    """Summarize verified evidence, not user-supplied status labels."""
    evidence_checks = [validate_campaign_evidence(item) for item in campaigns]
    verifier_checks = [validate_verifier_for_dashboard(item) for item in campaigns]
    return {
        "campaigns_total": len(campaigns),
        "smoke_tests": sum(
            item.get("model_submission", {}).get("experiment_class") == "SMOKE_TEST_ONLY"
            for item in campaigns
        ),
        "domain_faithful_bounded": sum(
            item.get("model_submission", {}).get("experiment_class") == "DOMAIN_FAITHFUL_BOUNDED"
            for item in campaigns
        ),
        "evidence_integrity_passed": sum(check["valid"] for check in evidence_checks),
        "evidence_integrity_failed": sum(not check["valid"] for check in evidence_checks),
        "independent_verification_candidates": sum(check["valid_candidate"] for check in verifier_checks),
        "independent_reproductions": sum(check["externally_reviewed"] for check in verifier_checks),
        "independent_verification_pending": sum(
            item.get("independent_verification_record", {}).get("status") == "NOT_RUN"
            for item in campaigns
        ),
        # No proof-validation protocol is wired into this dashboard yet.
        # Never infer a formal proof from a free-form status string.
        "formal_proofs": 0,
        "formal_proof_artifacts_pending_review": sum(
            isinstance(item.get("formal_proof"), dict)
            and item["formal_proof"].get("compiler_result") == "SUCCESS"
            and bool(item["formal_proof"].get("artifact_digest"))
            for item in campaigns
        ),
        "assurance": "BLOCKED",
        "solution_claim": False,
    }
