"""Independent computational reproduction provenance and review.

This module compares retained IMIA experiment records. It does not launch
experiments, provide a second execution backend, or establish empirical truth.
A comparison is evidence for review, not an automatic knowledge transition.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, timezone
import json
from hashlib import sha256
from typing import Any

PROVENANCE_SCHEMA = "imia.execution-provenance.v1"
COMPARISON_SCHEMA = "imia.reproduction-comparison.v1"
REVIEW_SCHEMA = "imia.reproduction-review.v1"


def _canonical(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def _digest(value: Any) -> str:
    return sha256(_canonical(value).encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class ExecutionProvenance:
    schema: str
    execution_id: str
    backend_id: str
    backend_version: str
    execution_instance_id: str
    platform: str
    runtime: str
    problem_digest: str
    result_digest: str
    configuration_digest: str
    environment_digest: str
    recorded_at: str
    provenance_digest: str

    def validate(self) -> list[str]:
        errors: list[str] = []
        if self.schema != PROVENANCE_SCHEMA:
            errors.append("unsupported execution provenance schema")
        for field in (
            "execution_id", "backend_id", "backend_version",
            "execution_instance_id", "platform", "runtime",
            "problem_digest", "result_digest", "configuration_digest",
            "environment_digest", "recorded_at",
        ):
            value = getattr(self, field)
            if not isinstance(value, str) or not value.strip():
                errors.append(f"{field} must be a non-empty string")
        payload = asdict(self)
        claimed = payload.pop("provenance_digest")
        try:
            if not isinstance(claimed, str) or _digest(payload) != claimed:
                errors.append("provenance digest mismatch")
        except (TypeError, ValueError):
            errors.append("provenance contains non-canonical values")
        return errors

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def create_execution_provenance(
    experiment_record: dict[str, Any],
    *,
    backend_id: str,
    backend_version: str,
    execution_instance_id: str,
    platform: str,
    runtime: str,
    configuration: dict[str, Any] | None = None,
    environment: dict[str, Any] | None = None,
    execution_id: str,
) -> ExecutionProvenance:
    """Attach caller-declared backend/runtime identity to a retained run.

    Identity fields are declarations, not hardware attestation. The function
    hashes the supplied configuration/environment for later comparison.
    """
    if not isinstance(experiment_record, dict):
        raise ValueError("experiment_record must be an object")
    if experiment_record.get("schema") != "imia.computational-experiment/1.0":
        raise ValueError("unsupported experiment record")
    problem_digest = experiment_record.get("problem_digest")
    result_digest = experiment_record.get("result_digest")
    if not isinstance(problem_digest, str) or not isinstance(result_digest, str):
        raise ValueError("experiment record must retain problem and result digests")
    fields = {
        "execution_id": execution_id,
        "backend_id": backend_id,
        "backend_version": backend_version,
        "execution_instance_id": execution_instance_id,
        "platform": platform,
        "runtime": runtime,
    }
    if any(not isinstance(v, str) or not v.strip() for v in fields.values()):
        raise ValueError("execution and environment identity fields must be non-empty")
    config_digest = _digest(configuration or {})
    environment_digest = _digest(environment or {})
    payload = {
        "schema": PROVENANCE_SCHEMA,
        **fields,
        "problem_digest": problem_digest,
        "result_digest": result_digest,
        "configuration_digest": config_digest,
        "environment_digest": environment_digest,
        "recorded_at": datetime.now(timezone.utc).isoformat(),
    }
    return ExecutionProvenance(**payload, provenance_digest=_digest(payload))


def compare_independent_reproduction(
    original: ExecutionProvenance | dict[str, Any],
    reproduction: ExecutionProvenance | dict[str, Any],
) -> dict[str, Any]:
    """Compare two runs without treating a repeated same-environment run as independent."""
    def restore(value: ExecutionProvenance | dict[str, Any]) -> ExecutionProvenance:
        return value if isinstance(value, ExecutionProvenance) else ExecutionProvenance(**value)

    try:
        first, second = restore(original), restore(reproduction)
    except (TypeError, KeyError) as exc:
        raise ValueError(f"invalid provenance record: {exc}") from exc
    errors = first.validate() + second.validate()
    if errors:
        return {
            "schema": COMPARISON_SCHEMA,
            "status": "INSUFFICIENT_EVIDENCE",
            "errors": errors,
            "independence": "UNESTABLISHED",
            "knowledge_promoted": False,
            "scientific_truth_established": False,
        }
    if first.execution_id == second.execution_id:
        status, independence = "INSUFFICIENT_EVIDENCE", "DUPLICATE_EXECUTION_ID"
    elif first.problem_digest != second.problem_digest:
        status, independence = "INCOMPARABLE", "PROBLEM_DIGEST_MISMATCH"
    else:
        independent_environment = (
            first.backend_id != second.backend_id
            or first.backend_version != second.backend_version
            or first.platform != second.platform
            or first.runtime != second.runtime
            or first.environment_digest != second.environment_digest
            or first.execution_instance_id != second.execution_instance_id
        )
        if not independent_environment:
            status, independence = "NOT_INDEPENDENT", "SAME_DECLARED_EXECUTION_ENVIRONMENT"
        elif first.result_digest == second.result_digest:
            status, independence = "INDEPENDENT_MATCH", "DISTINCT_DECLARED_ENVIRONMENT"
        else:
            status, independence = "DIVERGENCE", "DISTINCT_DECLARED_ENVIRONMENT"
    return {
        "schema": COMPARISON_SCHEMA,
        "original_execution_id": first.execution_id,
        "reproduction_execution_id": second.execution_id,
        "problem_digest_match": first.problem_digest == second.problem_digest,
        "result_digest_match": first.result_digest == second.result_digest,
        "original_environment_digest": first.environment_digest,
        "reproduction_environment_digest": second.environment_digest,
        "original_backend": first.backend_id,
        "reproduction_backend": second.backend_id,
        "independence": independence,
        "status": status,
        "requires_human_review": True,
        "knowledge_promoted": False,
        "scientific_truth_established": False,
    }


def review_reproduction(
    comparison: dict[str, Any],
    *,
    reviewer: str,
    decision: str,
    note: str = "",
) -> dict[str, Any]:
    """Record an explicit review decision; never changes campaign knowledge state."""
    if not isinstance(comparison, dict) or comparison.get("schema") != COMPARISON_SCHEMA:
        raise ValueError("unsupported reproduction comparison")
    if not isinstance(reviewer, str) or not reviewer.strip():
        raise ValueError("reviewer must identify the reviewer")
    if not isinstance(note, str):
        raise ValueError("note must be a string")
    allowed = {
        "ACCEPT_AS_COMPUTATIONAL_REPRODUCTION",
        "REJECT_REPRODUCTION_CLAIM",
        "REQUEST_ADDITIONAL_REPRODUCTION",
        "MARK_INCONCLUSIVE",
    }
    if decision not in allowed:
        raise ValueError("unsupported reproduction review decision")
    if decision == "ACCEPT_AS_COMPUTATIONAL_REPRODUCTION" and comparison.get("status") != "INDEPENDENT_MATCH":
        raise ValueError("acceptance requires an INDEPENDENT_MATCH comparison")
    return {
        "schema": REVIEW_SCHEMA,
        "comparison_digest": _digest(comparison),
        "reviewer": reviewer.strip(),
        "decision": decision,
        "note": note,
        "reviewed_at": datetime.now(timezone.utc).isoformat(),
        "scope": "COMPUTATIONAL_REPRODUCIBILITY_ONLY",
        "knowledge_promoted": False,
        "policy_activated": False,
        "empirical_replication_established": False,
        "scientific_truth_established": False,
    }
