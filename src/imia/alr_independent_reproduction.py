"""Fail-closed comparison of independently supplied ALR run manifests.

This module does not authenticate identities, retrieve artifacts, or authorize
scientific-claim promotion. Matching declarations are recorded as unverified
until CampaignEvidenceRegistry and TECT-X independently validate the evidence.
"""
from __future__ import annotations

from collections.abc import Mapping
import re
from typing import Any

from imia.alr_assurance_contract import canonical_digest, require_digest, require_nonempty


class ALRReproductionError(ValueError):
    """Invalid reproduction record or independence claim."""


_FIELDS = {
    "run_id",
    "operator_id",
    "implementation_id",
    "environment_digest",
    "source_commit",
    "input_digest",
    "output_digest",
    "command_digest",
    "toolchain_digest",
    "raw_output_locator",
    "completed",
}
_COMMIT = re.compile(r"^[0-9a-f]{40}$")


def _validate_run(run: Mapping[str, Any], label: str) -> None:
    if not isinstance(run, Mapping):
        raise ALRReproductionError(f"{label} must be a mapping")
    if set(run) != _FIELDS:
        missing = sorted(_FIELDS - set(run))
        unexpected = sorted(repr(key) for key in set(run) - _FIELDS)
        raise ALRReproductionError(
            f"{label} fields are invalid; missing={missing}, unexpected={unexpected}"
        )
    for field in ("run_id", "operator_id", "implementation_id", "raw_output_locator"):
        try:
            require_nonempty(run[field], f"{label}.{field}")
        except (TypeError, ValueError) as exc:
            raise ALRReproductionError(str(exc)) from exc
    if not isinstance(run["source_commit"], str) or not _COMMIT.fullmatch(
        run["source_commit"]
    ):
        raise ALRReproductionError(
            f"{label}.source_commit must be a full lowercase 40-character commit SHA"
        )
    for field in (
        "environment_digest",
        "input_digest",
        "output_digest",
        "command_digest",
        "toolchain_digest",
    ):
        try:
            require_digest(run[field], f"{label}.{field}")
        except (TypeError, ValueError) as exc:
            raise ALRReproductionError(str(exc)) from exc
    if run["completed"] is not True:
        raise ALRReproductionError(f"{label} did not complete successfully")


def assess_independent_reproduction(
    *,
    primary_run: Mapping[str, Any],
    independent_run: Mapping[str, Any],
    required_input_digest: str,
    required_source_commit: str,
) -> dict[str, Any]:
    """Compare pinned run manifests without claiming authenticated reproduction.

    A matching digest is only a declared-manifest match. Raw artifacts are not
    fetched or rehashed here, and operator/environment identity is not attested.
    """
    _validate_run(primary_run, "primary_run")
    _validate_run(independent_run, "independent_run")
    try:
        require_digest(required_input_digest, "required_input_digest")
    except (TypeError, ValueError) as exc:
        raise ALRReproductionError(str(exc)) from exc
    if not isinstance(required_source_commit, str) or not _COMMIT.fullmatch(
        required_source_commit
    ):
        raise ALRReproductionError(
            "required_source_commit must be a full lowercase 40-character commit SHA"
        )

    if primary_run["run_id"] == independent_run["run_id"]:
        raise ALRReproductionError("reproduction runs must have distinct run IDs")
    if primary_run["operator_id"] == independent_run["operator_id"]:
        raise ALRReproductionError("independent run requires a distinct operator")
    if primary_run["implementation_id"] == independent_run["implementation_id"]:
        raise ALRReproductionError("independent run requires a distinct implementation")
    if primary_run["environment_digest"] == independent_run["environment_digest"]:
        raise ALRReproductionError("independent run requires a distinct environment")
    for label, run in (
        ("primary_run", primary_run),
        ("independent_run", independent_run),
    ):
        if run["input_digest"] != required_input_digest:
            raise ALRReproductionError(
                f"{label} input digest differs from required input"
            )
        if run["source_commit"] != required_source_commit:
            raise ALRReproductionError(
                f"{label} source commit differs from pinned commit"
            )
    if primary_run["command_digest"] != independent_run["command_digest"]:
        raise ALRReproductionError("run command digests differ")
    if primary_run["toolchain_digest"] != independent_run["toolchain_digest"]:
        raise ALRReproductionError("run toolchain digests differ")

    output_match = primary_run["output_digest"] == independent_run["output_digest"]
    status = "RECORDED_UNVERIFIED" if output_match else "NOT_REPRODUCED"
    reason = (
        "DECLARED_OUTPUT_DIGESTS_MATCH"
        if output_match
        else "DECLARED_OUTPUT_DIGEST_MISMATCH"
    )
    body = {
        "schema": "imia.alr-independent-reproduction.v1",
        "primary_run_digest": canonical_digest(dict(primary_run)),
        "independent_run_digest": canonical_digest(dict(independent_run)),
        "required_input_digest": required_input_digest,
        "required_source_commit": required_source_commit,
        "output_match": output_match,
        "status": status,
        "reason": reason,
        "independence": {
            "distinct_run_ids": True,
            "distinct_operators": "ASSERTED_BY_MANIFEST",
            "distinct_implementations": "ASSERTED_BY_MANIFEST",
            "distinct_environment_digests": "ASSERTED_BY_MANIFEST",
            "identity_authenticated": False,
            "environment_attested": False,
        },
        "raw_artifacts_retrieved_and_rehashed": False,
        "campaign_registry_validated": False,
        "scientific_truth_established": False,
        "claim_state_transition": "NONE",
        "evidence_promotion": "NOT_AUTHORIZED",
        "tect_x_governance": "REVIEW_REQUIRED",
    }
    return {**body, "reproduction_digest": canonical_digest(body)}
