"""Independent laboratory reproduction assessment for ALR-06."""
from __future__ import annotations
from collections.abc import Mapping
from typing import Any
from imia.alr_assurance_contract import canonical_digest, require_digest, require_nonempty

class ALRReproductionError(ValueError):
    """Invalid reproduction record or independence claim."""

_FIELDS = {"run_id", "operator_id", "environment_digest", "source_commit",
           "input_digest", "output_digest", "command_digest", "toolchain_digest",
           "raw_output_locator", "completed"}

def _validate_run(run: Mapping[str, Any], label: str) -> None:
    if not isinstance(run, Mapping) or set(run) != _FIELDS:
        raise ALRReproductionError(f"{label} fields are missing or unexpected")
    for field in ("run_id", "operator_id", "source_commit", "raw_output_locator"):
        require_nonempty(run[field], f"{label}.{field}")
    for field in ("environment_digest", "input_digest", "output_digest",
                  "command_digest", "toolchain_digest"):
        require_digest(run[field], f"{label}.{field}")
    if run["completed"] is not True:
        raise ALRReproductionError(f"{label} did not complete successfully")

def assess_independent_reproduction(*, primary_run: Mapping[str, Any],
                                    independent_run: Mapping[str, Any],
                                    required_input_digest: str,
                                    required_source_commit: str) -> dict[str, Any]:
    """Require two independently operated runs over identical pinned inputs."""
    _validate_run(primary_run, "primary_run")
    _validate_run(independent_run, "independent_run")
    require_digest(required_input_digest, "required_input_digest")
    require_nonempty(required_source_commit, "required_source_commit")
    if primary_run["run_id"] == independent_run["run_id"]:
        raise ALRReproductionError("reproduction runs must have distinct run IDs")
    if primary_run["operator_id"] == independent_run["operator_id"]:
        raise ALRReproductionError("independent run requires a distinct operator")
    if primary_run["environment_digest"] == independent_run["environment_digest"]:
        raise ALRReproductionError("independent run requires a distinct environment")
    for label, run in (("primary_run", primary_run), ("independent_run", independent_run)):
        if run["input_digest"] != required_input_digest:
            raise ALRReproductionError(f"{label} input digest differs from required input")
        if run["source_commit"] != required_source_commit:
            raise ALRReproductionError(f"{label} source commit differs from pinned commit")
    if primary_run["output_digest"] != independent_run["output_digest"]:
        status = "NOT_REPRODUCED"
        reason = "OUTPUT_DIGEST_MISMATCH"
    else:
        status = "REPRODUCED"
        reason = "INDEPENDENT_OUTPUTS_MATCH"
    body = {
        "schema": "imia.alr-independent-reproduction.v1",
        "primary_run_digest": canonical_digest(dict(primary_run)),
        "independent_run_digest": canonical_digest(dict(independent_run)),
        "required_input_digest": required_input_digest,
        "required_source_commit": required_source_commit,
        "output_match": status == "REPRODUCED",
        "status": status,
        "reason": reason,
        "independence": {
            "distinct_run_ids": True, "distinct_operators": True,
            "distinct_environment_digests": True,
        },
        "scientific_truth_established": False,
    }
    return {**body, "reproduction_digest": canonical_digest(body)}
