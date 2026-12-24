"""Fail-closed completion gate for six-problem research cycles."""
from __future__ import annotations

from dataclasses import asdict
from typing import Any

from imia.campaign_evidence_registry import (
    CAMPAIGN_IDS,
    CampaignEvidenceRegistry,
    canonical_digest,
)
from imia.campaign_execution_attestation import CampaignExecutionAttestationRegistry
from imia.independent_review_registry import IndependentReviewRegistry

SCHEMA = "imia.six-campaign-execution-gate.v2"
FORMAL_OUTCOMES = {"PASSED", "FAILED", "INCONCLUSIVE"}

def _nonempty(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())

def _artifact_errors(record: dict[str, Any], label: str) -> list[str]:
    """Verify content-addressed artifact payload integrity, not author identity."""
    errors: list[str] = []
    if not _nonempty(record.get("artifact_id")):
        errors.append(f"{label} artifact_id is required")
    payload = record.get("artifact_payload")
    payload_valid = isinstance(payload, dict) and bool(payload)
    if not payload_valid:
        errors.append(f"{label} artifact_payload must be a non-empty JSON object")
    digest = record.get("artifact_digest")
    digest_valid = (isinstance(digest, str) and len(digest) == 64
                    and all(character in "0123456789abcdef" for character in digest))
    if digest is None or (isinstance(digest, str) and not digest.strip()):
        errors.append(f"{label} artifact_digest is required")
    elif not digest_valid:
        errors.append(f"{label} artifact_digest must be a lowercase SHA-256 hex digest")
    elif payload_valid:
        try:
            actual = canonical_digest(payload)
        except (TypeError, ValueError):
            errors.append(f"{label} artifact_payload is not canonical JSON data")
        else:
            if digest != actual:
                errors.append(f"{label} artifact_digest mismatch")
    return errors


def evaluate_cycle(registry: CampaignEvidenceRegistry, *, cycle_id: str,
                   formal_checks: dict[str, dict[str, Any]],
                   adversarial_reviews: dict[str, dict[str, Any]],
                   independent_reviews: dict[str, dict[str, Any]],
                   review_registry: IndependentReviewRegistry | None = None,
                   review_attestation_ids: dict[str, str] | None = None,
                   require_authenticated_reviews: bool = True,
                   execution_registry: CampaignExecutionAttestationRegistry | None = None,
                   execution_attestation_ids: dict[str, dict[str, str]] | None = None,
                   execution_artifacts: dict[str, dict[str, Any]] | None = None,
                   require_authenticated_execution: bool = True) -> dict[str, Any]:
    """Evaluate dossier completeness; never certify a theorem or execute research."""
    if not isinstance(registry, CampaignEvidenceRegistry):
        raise TypeError("registry must be a CampaignEvidenceRegistry")
    if not _nonempty(cycle_id):
        raise ValueError("cycle_id must be a non-empty string")
    if not isinstance(require_authenticated_reviews, bool):
        raise TypeError("require_authenticated_reviews must be a bool")
    if not isinstance(require_authenticated_execution, bool):
        raise TypeError("require_authenticated_execution must be a bool")
    if execution_registry is not None and not isinstance(
        execution_registry, CampaignExecutionAttestationRegistry
    ):
        raise TypeError(
            "execution_registry must be a CampaignExecutionAttestationRegistry or None"
        )
    if execution_attestation_ids is not None and not isinstance(
        execution_attestation_ids, dict
    ):
        raise TypeError("execution_attestation_ids must be a mapping")
    if execution_artifacts is not None and not isinstance(execution_artifacts, dict):
        raise TypeError("execution_artifacts must be a mapping")
    if review_registry is not None and not isinstance(review_registry, IndependentReviewRegistry):
        raise TypeError("review_registry must be an IndependentReviewRegistry or None")
    if review_attestation_ids is not None and (
        not isinstance(review_attestation_ids, dict)
        or any(not isinstance(key, str) or not isinstance(value, str)
               for key, value in review_attestation_ids.items())
    ):
        raise TypeError("review_attestation_ids must map run IDs to attestation IDs")
    if review_registry is not None and review_attestation_ids is None:
        review_attestation_ids = {}
    for name, value in (("formal_checks", formal_checks),
                        ("adversarial_reviews", adversarial_reviews),
                        ("independent_reviews", independent_reviews)):
        if not isinstance(value, dict):
            raise TypeError(f"{name} must be a mapping keyed by campaign run_id")

    selected = [r for r in registry.campaigns.values()
                if isinstance(r.metadata, dict) and r.metadata.get("cycle_id") == cycle_id]
    by_problem: dict[str, list[Any]] = {}
    errors: list[str] = []
    for record in selected:
        by_problem.setdefault(record.problem_id, []).append(record)
    for problem_id in CAMPAIGN_IDS:
        count = len(by_problem.get(problem_id, []))
        if count == 0:
            errors.append(f"missing campaign dossier: {problem_id}")
        elif count > 1:
            errors.append(f"duplicate campaign dossiers for {problem_id}: {count}")
    for problem_id in sorted(set(by_problem) - set(CAMPAIGN_IDS)):
        errors.append(f"unexpected campaign problem_id: {problem_id}")

    dossiers = []
    for problem_id in CAMPAIGN_IDS:
        records = by_problem.get(problem_id, [])
        if len(records) != 1:
            continue
        record = records[0]
        validation = registry.validate_campaign(record)
        local = list(validation.errors)
        if not record.output:
            local.append("campaign output must not be empty")
        if not record.evidence_ids:
            local.append("at least one linked evidence record is required")

        formal = formal_checks.get(record.run_id)
        formal_status = formal.get("status") if isinstance(formal, dict) else "NOT_RECORDED"
        if not isinstance(formal, dict):
            local.append("formal-check outcome is missing")
        else:
            if formal_status not in FORMAL_OUTCOMES:
                local.append("formal-check status must be PASSED, FAILED, or INCONCLUSIVE")
            local.extend(_artifact_errors(formal, "formal-check"))
            if not _nonempty(formal.get("checker_id")):
                local.append("formal-check checker_id is required")

        adversarial = adversarial_reviews.get(record.run_id)
        adversarial_status = adversarial.get("status") if isinstance(adversarial, dict) else "NOT_RECORDED"
        if not isinstance(adversarial, dict):
            local.append("adversarial review record is missing")
        else:
            if adversarial_status != "COMPLETED":
                local.append("adversarial review must be COMPLETED")
            if not _nonempty(adversarial.get("reviewer_id")):
                local.append("adversarial reviewer_id is required")
            if not _nonempty(adversarial.get("disposition")):
                local.append("adversarial review disposition is required")
            local.extend(_artifact_errors(adversarial, "adversarial review"))

        independent = independent_reviews.get(record.run_id)
        independent_authenticated = False
        independent_status = independent.get("status") if isinstance(independent, dict) else "NOT_RECORDED"
        if not isinstance(independent, dict):
            local.append("independent review record is missing")
        else:
            if independent_status != "COMPLETED":
                local.append("independent review must be COMPLETED")
            if not _nonempty(independent.get("reviewer_id")):
                local.append("independent reviewer_id is required")
            if independent.get("reviewer_id") == record.operator_id:
                local.append("independent reviewer must differ from campaign operator")
            if not _nonempty(independent.get("disposition")):
                local.append("independent review disposition is required")
            local.extend(_artifact_errors(independent, "independent review"))
            if require_authenticated_reviews and review_registry is None:
                local.append("authenticated independent-review registry is required")
            if review_registry is not None:
                attestation_id = review_attestation_ids.get(record.run_id)
                if not _nonempty(attestation_id):
                    local.append("authenticated independent-review attestation is missing")
                else:
                    verified = review_registry.verify(
                        attestation_id,
                        run_id=record.run_id,
                        problem_id=record.problem_id,
                        operator_id=record.operator_id,
                        primary_environment_id=record.environment_id,
                        primary_implementation_id=record.implementation_id,
                        output_digest=record.output_digest,
                        reproduction_digest=record.reproduction.payload_digest,
                        artifact=independent.get("artifact_payload"),
                    )
                    if not verified.get("valid"):
                        local.append(
                            "independent-review attestation rejected: "
                            + str(verified.get("decision"))
                        )
                    else:
                        if verified.get("reviewer_id") != independent.get("reviewer_id"):
                            local.append("attested reviewer does not match independent review record")
                        if verified.get("disposition") != independent.get("disposition"):
                            local.append("attested disposition does not match independent review record")
                        independent_authenticated = (
                            verified.get("reviewer_id") == independent.get("reviewer_id")
                            and verified.get("disposition") == independent.get("disposition")
                        )


        primary_execution_authenticated = False
        reproduction_execution_authenticated = False
        safe_stop_authenticated = False
        if require_authenticated_execution and execution_registry is None:
            local.append("authenticated campaign execution registry is required")
        if execution_registry is not None:
            if not execution_registry.audit_is_valid():
                local.append("campaign execution attestation registry audit is invalid")
            attestation_pair = (
                execution_attestation_ids.get(record.run_id)
                if isinstance(execution_attestation_ids, dict) else None
            )
            artifact_pair = (
                execution_artifacts.get(record.run_id)
                if isinstance(execution_artifacts, dict) else None
            )
            if not isinstance(attestation_pair, dict):
                local.append("primary and reproduction execution attestation IDs are required")
            if not isinstance(artifact_pair, dict):
                local.append("primary and reproduction execution artifacts are required")
            if isinstance(attestation_pair, dict) and isinstance(artifact_pair, dict):
                record_digest = canonical_digest(asdict(record))
                reproduction_digest = record.reproduction.payload_digest
                primary_id = attestation_pair.get("primary")
                primary_artifact = artifact_pair.get("primary")
                if not _nonempty(primary_id) or not isinstance(primary_artifact, dict):
                    local.append("primary execution attestation or artifact is missing")
                else:
                    primary_result = execution_registry.verify(
                        primary_id,
                        run_id=record.run_id,
                        problem_id=record.problem_id,
                        role="PRIMARY",
                        implementation_id=record.implementation_id,
                        operator_id=record.operator_id,
                        environment_id=record.environment_id,
                        primary_implementation_id=record.implementation_id,
                        primary_operator_id=record.operator_id,
                        primary_environment_id=record.environment_id,
                        campaign_record_digest=record_digest,
                        reproduction_digest=reproduction_digest,
                        artifact=primary_artifact,
                    )
                    if not primary_result.get("valid"):
                        local.append(
                            "primary execution attestation rejected: "
                            + str(primary_result.get("decision"))
                        )
                    else:
                        primary_execution_authenticated = True
                reproduction_id = attestation_pair.get("reproduction")
                reproduction_artifact = artifact_pair.get("reproduction")
                if (
                    not _nonempty(reproduction_id)
                    or not isinstance(reproduction_artifact, dict)
                ):
                    local.append("reproduction execution attestation or artifact is missing")
                else:
                    reproduction_result = execution_registry.verify(
                        reproduction_id,
                        run_id=record.run_id,
                        problem_id=record.problem_id,
                        role="REPRODUCTION",
                        implementation_id=record.reproduction.implementation_id,
                        operator_id=record.reproduction.operator_id,
                        environment_id=record.reproduction.environment_id,
                        primary_implementation_id=record.implementation_id,
                        primary_operator_id=record.operator_id,
                        primary_environment_id=record.environment_id,
                        campaign_record_digest=record_digest,
                        reproduction_digest=reproduction_digest,
                        artifact=reproduction_artifact,
                    )
                    if not reproduction_result.get("valid"):
                        local.append(
                            "reproduction execution attestation rejected: "
                            + str(reproduction_result.get("decision"))
                        )
                    else:
                        reproduction_execution_authenticated = True
                safe_stop_id = attestation_pair.get("safe_stop")
                safe_stop_artifact = artifact_pair.get("safe_stop")
                if (
                    not _nonempty(safe_stop_id)
                    or not isinstance(safe_stop_artifact, dict)
                ):
                    local.append("safe-stop attestation or artifact is missing")
                else:
                    safe_stop_result = execution_registry.verify(
                        safe_stop_id,
                        run_id=record.run_id,
                        problem_id=record.problem_id,
                        role="SAFE_STOP",
                        implementation_id=record.implementation_id,
                        operator_id=record.operator_id,
                        environment_id=record.environment_id,
                        primary_implementation_id=record.implementation_id,
                        primary_operator_id=record.operator_id,
                        primary_environment_id=record.environment_id,
                        campaign_record_digest=record_digest,
                        reproduction_digest=reproduction_digest,
                        artifact=safe_stop_artifact,
                    )
                    if not safe_stop_result.get("valid"):
                        local.append(
                            "safe-stop attestation rejected: "
                            + str(safe_stop_result.get("decision"))
                        )
                    else:
                        safe_stop_authenticated = True

        dossiers.append({
            "problem_id": problem_id, "run_id": record.run_id,
            "campaign_record_valid": validation.valid,
            "output_digest_verified": validation.output_digest_verified,
            "reproduction_digest_verified": validation.reproduction_digest_verified,
            "reproduction_output_matches": validation.reproduction_output_matches,
            "formal_check_status": formal_status,
            "formal_check_passed": formal_status == "PASSED",
            "adversarial_review_status": adversarial_status,
            "independent_review_status": independent_status,
            "independent_review_authenticated": independent_authenticated,
            "primary_execution_authenticated": primary_execution_authenticated,
            "reproduction_execution_authenticated": reproduction_execution_authenticated,
            "safe_stop_authenticated": safe_stop_authenticated,
            "execution_authenticated": (
                primary_execution_authenticated
                and reproduction_execution_authenticated
                and safe_stop_authenticated
            ),
            "complete": not local, "errors": local, "solution_claim": False,
        })
        errors.extend(f"{problem_id}: {item}" for item in local)

    complete = len(dossiers) == len(CAMPAIGN_IDS) and not errors
    return {
        "schema": SCHEMA, "cycle_id": cycle_id,
        "status": "COMPLETE" if complete else "BLOCKED",
        "cycle_complete": complete, "campaigns_expected": len(CAMPAIGN_IDS),
        "campaigns_found": len(selected),
        "campaigns_valid": sum(d["campaign_record_valid"] for d in dossiers),
        "dossiers": dossiers, "errors": errors,
        "cross_campaign_synthesis_ready": complete,
        "solution_claim": False, "theorem_verified": False,
        "execution_attestations_authenticated": bool(dossiers) and all(
            item["execution_authenticated"] for item in dossiers
        ),
        "independent_reviews_authenticated": bool(dossiers) and all(
            item["independent_review_authenticated"] for item in dossiers
        ),
        "limitations": [
            "Checks record structure, content-addressed artifact digest consistency, and declared assurance metadata only.",
            "Artifact hashes detect payload changes but do not authenticate authors, checker identity, signatures, or external evidence.",
            "Authenticated execution attestations bind primary and reproduction records to host-authorized operators, implementations, environments and manifests.",
            "Formal-check failures and inconclusive outcomes remain visible and are never converted to passes.",
            "Cycle completion is not a mathematical proof, discovery, or Millennium Prize solution.",
        ],
    }
