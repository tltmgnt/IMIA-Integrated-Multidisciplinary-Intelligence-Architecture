"""Campaign-pipeline integration for domain contracts and evidence envelopes.

The pipeline labels current bounded probes as smoke tests and records the
absence of independent reproduction explicitly. Structural validation is not
a mathematical fidelity assessment or theorem certificate.
"""
from __future__ import annotations

from typing import Any

from imia.domain_model import (
    VERIFICATION_SCHEMA,
    contract_to_dict,
    get_domain_contract,
    validate_model_submission,
)


def attach_domain_evidence(campaign: dict[str, Any], environment: dict[str, Any]) -> dict[str, Any]:
    """Return a campaign record with a validated smoke-test model and digests."""
    if not isinstance(campaign, dict) or campaign.get("problem_id") is None:
        raise ValueError("campaign must include problem_id")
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

    from imia.campaign_assurance import canonical_digest

    evidence = {
        "schema": "imia.campaign.evidence-envelope/1",
        "frozen_input": {"problem_id": problem_id},
        "frozen_input_sha256": canonical_digest({"problem_id": problem_id}),
        "output_sha256": canonical_digest(probe["output"]),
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
    result["model_validation"] = {"valid": True, "errors": [], "classification": "SMOKE_TEST_ONLY"}
    result["evidence_envelope"] = evidence
    result["independent_verification_record"] = verifier
    result["assurance"] = "BLOCKED"
    result["solution_claim"] = False
    return result


def campaign_pipeline_dashboard(campaigns: list[dict[str, Any]]) -> dict[str, Any]:
    """Summarize evidence classes without conflating replay and reproduction."""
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
        "independent_reproductions": sum(
            item.get("independent_verification_record", {}).get("status") == "VERIFIED"
            for item in campaigns
        ),
        "independent_verification_pending": sum(
            item.get("independent_verification_record", {}).get("status") == "NOT_RUN"
            for item in campaigns
        ),
        "formal_proofs": sum(item.get("formal_proof") == "VERIFIED" for item in campaigns),
        "assurance": "BLOCKED",
        "solution_claim": False,
    }
