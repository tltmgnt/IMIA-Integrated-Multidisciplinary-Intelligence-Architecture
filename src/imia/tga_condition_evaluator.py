"""Evidence-bound, non-authorizing TGA-Ω M2.4 condition assessment.

This module checks the integrity and exact-plan/state binding of supplied
condition-evidence records. It does not authenticate their producer, prove the
underlying observation true, execute a transformation, or close a research gap.
Those are separate independent-verification and governance responsibilities.
"""
from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Mapping, Sequence
from typing import Any

from imia.tga_transformation_plan import validate_transformation_plan

EVIDENCE_SCHEMA = "imia.tga.condition-evidence.v1"
ASSESSMENT_SCHEMA = "imia.tga.condition-assessment.v1"
_SHA256 = re.compile(r"^[0-9a-f]{64}$")
_PHASES = {"PRECONDITION", "POSTCONDITION"}
_OUTCOMES = {"SUPPORTS", "CONTRADICTS"}


def _canonical_json(value: Any) -> bytes:
    try:
        return json.dumps(
            value, sort_keys=True, separators=(",", ":"),
            ensure_ascii=False, allow_nan=False,
        ).encode("utf-8")
    except (TypeError, ValueError) as exc:
        raise ValueError("evidence fields must be finite JSON-compatible values") from exc


def _is_digest(value: Any) -> bool:
    return isinstance(value, str) and _SHA256.fullmatch(value) is not None


def _require_digest(value: Any, name: str) -> str:
    if not _is_digest(value):
        raise ValueError(f"{name} must be a lowercase SHA-256 digest")
    return value


def _condition_digest(phase: str, condition: str) -> str:
    return hashlib.sha256(_canonical_json({
        "phase": phase,
        "condition": condition,
    })).hexdigest()


def _evidence_payload(record: Mapping[str, Any]) -> dict[str, Any]:
    return {key: value for key, value in record.items() if key != "evidence_digest"}


def create_condition_evidence(
    *,
    evidence_id: str,
    plan: Mapping[str, Any],
    phase: str,
    condition: str,
    observed_state_digest: str,
    evidence_artifact_digest: str,
    evaluation_context_digest: str,
    method_id: str,
    method_version: str,
    outcome: str,
) -> dict[str, Any]:
    """Create a digest-consistent evidence envelope; not a trusted attestation.

    The caller must supply digests of the actual external artifact and
    evaluation context. The helper only packages and hashes declarations; it
    does not inspect those artifacts or authenticate the caller.
    """
    errors = validate_transformation_plan(plan)
    if errors:
        raise ValueError("plan is invalid: " + "; ".join(errors))
    if not isinstance(evidence_id, str) or not evidence_id.strip():
        raise ValueError("evidence_id must be a non-empty string")
    if not isinstance(phase, str) or phase not in _PHASES:
        raise ValueError(f"phase must be one of {sorted(_PHASES)}")
    if not isinstance(condition, str) or not condition.strip():
        raise ValueError("condition must be a non-empty string")
    if condition not in plan["preconditions" if phase == "PRECONDITION" else "postconditions"]:
        raise ValueError("condition is not declared in the plan for this phase")
    for name, value in (("method_id", method_id), ("method_version", method_version)):
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{name} must be a non-empty string")
    if not isinstance(outcome, str) or outcome not in _OUTCOMES:
        raise ValueError(f"outcome must be one of {sorted(_OUTCOMES)}")

    record = {
        "schema": EVIDENCE_SCHEMA,
        "evidence_id": evidence_id,
        "plan_id": plan["plan_id"],
        "plan_digest": plan["plan_digest"],
        "phase": phase,
        "condition": condition,
        "condition_digest": _condition_digest(phase, condition),
        "source_state_digest": plan["source_state_digest"],
        "expected_state_digest": (
            plan["source_state_digest"] if phase == "PRECONDITION"
            else plan["target_state_digest"]
        ),
        "observed_state_digest": _require_digest(observed_state_digest, "observed_state_digest"),
        "evidence_artifact_digest": _require_digest(
            evidence_artifact_digest, "evidence_artifact_digest"
        ),
        "evaluation_context_digest": _require_digest(
            evaluation_context_digest, "evaluation_context_digest"
        ),
        "method_id": method_id,
        "method_version": method_version,
        "outcome": outcome,
    }
    record["evidence_digest"] = hashlib.sha256(_canonical_json(record)).hexdigest()
    return record


def _validate_evidence_record(
    record: Any,
    *,
    plan: Mapping[str, Any],
    phase: str,
    condition: str,
) -> tuple[str, str | None]:
    """Return (classification, evidence_id) without trusting record claims."""
    if not isinstance(record, Mapping):
        return "INVALID", None
    evidence_id = record.get("evidence_id") if isinstance(record.get("evidence_id"), str) else None
    required = {
        "schema", "evidence_id", "plan_id", "plan_digest", "phase", "condition",
        "condition_digest", "source_state_digest", "expected_state_digest",
        "observed_state_digest", "evidence_artifact_digest",
        "evaluation_context_digest", "method_id", "method_version", "outcome",
        "evidence_digest",
    }
    if set(record) != required:
        return "INVALID", evidence_id
    if record.get("schema") != EVIDENCE_SCHEMA:
        return "INVALID", evidence_id
    for key in ("evidence_id", "method_id", "method_version"):
        if not isinstance(record.get(key), str) or not record[key].strip():
            return "INVALID", evidence_id
    if record.get("phase") != phase or record.get("condition") != condition:
        return "INVALID", evidence_id
    if record.get("condition_digest") != _condition_digest(phase, condition):
        return "INVALID", evidence_id
    if not isinstance(record.get("outcome"), str) or record.get("outcome") not in _OUTCOMES:
        return "INVALID", evidence_id
    for key in (
        "plan_digest", "source_state_digest", "expected_state_digest",
        "observed_state_digest", "evidence_artifact_digest",
        "evaluation_context_digest", "evidence_digest",
    ):
        if not _is_digest(record.get(key)):
            return "INVALID", evidence_id
    try:
        actual_digest = hashlib.sha256(_canonical_json(_evidence_payload(record))).hexdigest()
    except ValueError:
        return "INVALID", evidence_id
    if record.get("evidence_digest") != actual_digest:
        return "INVALID", evidence_id

    expected_state = (
        plan["source_state_digest"] if phase == "PRECONDITION"
        else plan["target_state_digest"]
    )
    if (
        record.get("plan_id") != plan["plan_id"]
        or record.get("plan_digest") != plan["plan_digest"]
        or record.get("source_state_digest") != plan["source_state_digest"]
        or record.get("expected_state_digest") != expected_state
        or record.get("observed_state_digest") != expected_state
    ):
        return "STALE", evidence_id
    return record["outcome"], evidence_id


def _summarize_condition(classifications: list[str]) -> str:
    if not classifications:
        return "NOT_ASSESSED"
    if "INVALID" in classifications:
        return "INVALID"
    if "STALE" in classifications:
        return "STALE"
    outcomes = set(classifications)
    if outcomes == {"SUPPORTS"}:
        return "SUPPORTED"
    if outcomes == {"CONTRADICTS"}:
        return "CONTRADICTED"
    if outcomes == {"SUPPORTS", "CONTRADICTS"}:
        return "CONFLICTED"
    return "INVALID"


def _phase_summary(statuses: list[str]) -> str:
    if not statuses or all(status == "NOT_ASSESSED" for status in statuses):
        return "NOT_ASSESSED"
    # Integrity failures dominate semantic outcomes: malformed evidence must
    # never be hidden by a separate contradictory or supporting record.
    if "INVALID" in statuses:
        return "INVALID"
    if "STALE" in statuses:
        return "STALE"
    if "CONFLICTED" in statuses:
        return "CONFLICTED"
    if "CONTRADICTED" in statuses:
        return "CONTRADICTED"
    if all(status == "SUPPORTED" for status in statuses):
        return "ALL_SUPPORTED"
    return "INCOMPLETE"


def evaluate_plan_conditions(
    plan: Mapping[str, Any],
    evidence_records: Sequence[Mapping[str, Any]],
) -> dict[str, Any]:
    """Assess plan conditions using exact-digest-bound evidence envelopes.

    SUPPORTED means only that one or more internally consistent declarations
    support the condition. Authenticity and truth remain UNVERIFIED until an
    independent verifier validates the referenced artifacts and producer.
    """
    plan_errors = validate_transformation_plan(plan)
    if plan_errors:
        raise ValueError("plan is invalid: " + "; ".join(plan_errors))
    if isinstance(evidence_records, (str, bytes)) or not isinstance(evidence_records, Sequence):
        raise ValueError("evidence_records must be a sequence")

    results: dict[str, list[dict[str, Any]]] = {}
    all_records = list(evidence_records)
    evidence_id_counts: dict[str, int] = {}
    for record in all_records:
        if isinstance(record, Mapping) and isinstance(record.get("evidence_id"), str):
            evidence_id = record["evidence_id"]
            evidence_id_counts[evidence_id] = evidence_id_counts.get(evidence_id, 0) + 1
    duplicate_evidence_ids = {
        evidence_id for evidence_id, count in evidence_id_counts.items() if count > 1
    }
    for phase, field in (
        ("PRECONDITION", "preconditions"),
        ("POSTCONDITION", "postconditions"),
    ):
        for condition in plan[field]:
            classifications: list[str] = []
            ids: list[str] = []
            for record in all_records:
                if isinstance(record, Mapping) and (
                    record.get("phase") == phase and record.get("condition") == condition
                ):
                    classification, evidence_id = _validate_evidence_record(
                        record, plan=plan, phase=phase, condition=condition
                    )
                    if evidence_id in duplicate_evidence_ids:
                        classification = "INVALID"
                    classifications.append(classification)
                    if evidence_id:
                        ids.append(evidence_id)
            results[f"{phase}:{condition}"] = [{
                "phase": phase,
                "condition": condition,
                "status": _summarize_condition(classifications),
                "evidence_ids": sorted(ids),
                "record_count": len(classifications),
            }]

    flattened = [item[0] for item in results.values()]
    pre = [item["status"] for item in flattened if item["phase"] == "PRECONDITION"]
    post = [item["status"] for item in flattened if item["phase"] == "POSTCONDITION"]
    return {
        "schema": ASSESSMENT_SCHEMA,
        "plan_id": plan["plan_id"],
        "plan_digest": plan["plan_digest"],
        "source_state_digest": plan["source_state_digest"],
        "target_state_digest": plan["target_state_digest"],
        "preconditions": [item for item in flattened if item["phase"] == "PRECONDITION"],
        "postconditions": [item for item in flattened if item["phase"] == "POSTCONDITION"],
        "precondition_assessment": _phase_summary(pre),
        "postcondition_assessment": _phase_summary(post),
        "evidence_authenticity": "UNVERIFIED",
        "evidence_truth": "UNVERIFIED",
        "duplicate_evidence_ids": sorted(duplicate_evidence_ids),
        "unmatched_or_malformed_record_count": sum(
            1 for record in all_records
            if not isinstance(record, Mapping)
            or not any(
                record.get("phase") == phase and record.get("condition") == condition
                for phase, field in (
                    ("PRECONDITION", "preconditions"),
                    ("POSTCONDITION", "postconditions"),
                )
                for condition in plan[field]
            )
        ),
        "independent_verification": "NOT_PERFORMED",
        "execution": "NOT_AUTHORIZED",
        "authorization": "NOT_REQUESTED",
        "gap_closure": "NOT_AUTHORIZED",
    }
