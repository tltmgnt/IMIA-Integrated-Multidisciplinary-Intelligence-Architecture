"""Digest-bound condition-evidence evaluation for TGA-Ω transformation plans.

The evaluator checks evidence-record integrity and binding only. It does not
authenticate evidence sources, establish truth, perform experiments, or
authorize execution.
"""
from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Mapping
from typing import Any

from imia.tga_transformation_plan import validate_transformation_plan

EVIDENCE_SCHEMA = "imia.tga.condition-evidence.v1"
_SHA256 = re.compile(r"^[0-9a-f]{64}$")
_OUTCOMES = {"SATISFIED", "NOT_SATISFIED", "UNKNOWN"}


def _canonical(value: Any) -> bytes:
    try:
        return json.dumps(
            value, sort_keys=True, separators=(",", ":"),
            ensure_ascii=False, allow_nan=False,
        ).encode("utf-8")
    except (TypeError, ValueError) as exc:
        raise ValueError("evidence fields must be finite JSON-compatible values") from exc


def _nonempty(value: Any, field: str) -> str:
    if not isinstance(value, str) or not value.strip() or value.strip() != value:
        raise ValueError(f"{field} must be a non-empty trimmed string")
    return value


def create_condition_evidence(
    *,
    plan_digest: str,
    phase: str,
    condition: str,
    state_digest: str,
    evidence_ref: str,
    outcome: str,
) -> dict[str, Any]:
    """Create a self-consistent evidence-record envelope, not a trusted attestation."""
    for value, field in (
        (plan_digest, "plan_digest"), (state_digest, "state_digest")
    ):
        if not isinstance(value, str) or not _SHA256.fullmatch(value):
            raise ValueError(f"{field} must be a lowercase SHA-256 digest")
    _nonempty(condition, "condition")
    _nonempty(evidence_ref, "evidence_ref")
    if not isinstance(phase, str) or phase not in {"PRECONDITION", "POSTCONDITION"}:
        raise ValueError("phase must be PRECONDITION or POSTCONDITION")
    if not isinstance(outcome, str) or outcome not in _OUTCOMES:
        raise ValueError(f"outcome must be one of {sorted(_OUTCOMES)}")
    record = {
        "schema": EVIDENCE_SCHEMA,
        "plan_digest": plan_digest,
        "phase": phase,
        "condition": condition,
        "state_digest": state_digest,
        "evidence_ref": evidence_ref,
        "outcome": outcome,
    }
    record["evidence_digest"] = hashlib.sha256(_canonical(record)).hexdigest()
    return record


def validate_condition_evidence(
    record: Any, *, plan_digest: str, phase: str,
    condition: str, expected_state_digest: str,
) -> list[str]:
    """Validate envelope shape, content digest, and exact plan/condition binding."""
    if not isinstance(record, Mapping):
        return ["evidence record must be an object"]
    required = {
        "schema", "plan_digest", "phase", "condition", "state_digest",
        "evidence_ref", "outcome", "evidence_digest",
    }
    if set(record) != required:
        return ["evidence fields do not match the versioned contract"]
    errors = []
    if record.get("schema") != EVIDENCE_SCHEMA:
        errors.append("evidence schema is invalid")
    for field in ("plan_digest", "state_digest", "evidence_digest"):
        value = record.get(field)
        if not isinstance(value, str) or not _SHA256.fullmatch(value):
            errors.append(f"{field} must be a lowercase SHA-256 digest")
    for field in ("condition", "evidence_ref"):
        value = record.get(field)
        if not isinstance(value, str) or not value.strip() or value.strip() != value:
            errors.append(f"{field} must be a non-empty trimmed string")
    if record.get("plan_digest") != plan_digest:
        errors.append("evidence is bound to a different plan digest")
    if record.get("phase") != phase:
        errors.append("evidence phase does not match condition phase")
    if record.get("condition") != condition:
        errors.append("evidence condition does not match declared condition")
    if record.get("state_digest") != expected_state_digest:
        errors.append("evidence state digest does not match required plan state")
    if not isinstance(record.get("outcome"), str) or record.get("outcome") not in _OUTCOMES:
        errors.append("evidence outcome is invalid")
    try:
        payload = {key: value for key, value in record.items() if key != "evidence_digest"}
        expected = hashlib.sha256(_canonical(payload)).hexdigest()
        if record.get("evidence_digest") != expected:
            errors.append("evidence_digest does not match canonical evidence payload")
    except ValueError as exc:
        errors.append(str(exc))
    return errors


def evaluate_plan_conditions(
    plan: Any,
    *,
    precondition_evidence: Mapping[str, Any] | None = None,
    postcondition_evidence: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Evaluate declared evidence envelopes without asserting evidence truth.

    Missing records and invalid bindings are NOT_ASSESSED. A valid envelope's
    outcome is reported as a source-declared claim, never as independently
    verified fact.
    """
    plan_errors = validate_transformation_plan(plan)
    if plan_errors:
        raise ValueError("invalid transformation plan: " + "; ".join(plan_errors))
    if precondition_evidence is not None and not isinstance(precondition_evidence, Mapping):
        raise ValueError("precondition_evidence must be a mapping")
    if postcondition_evidence is not None and not isinstance(postcondition_evidence, Mapping):
        raise ValueError("postcondition_evidence must be a mapping")

    precondition_evidence = precondition_evidence or {}
    postcondition_evidence = postcondition_evidence or {}

    def evaluate(conditions, records, phase, state_digest):
        rows = []
        for condition in conditions:
            record = records.get(condition)
            if record is None:
                rows.append({
                    "condition": condition,
                    "status": "NOT_ASSESSED",
                    "reason": "MISSING_EVIDENCE",
                })
                continue
            errors = validate_condition_evidence(
                record,
                plan_digest=plan["plan_digest"],
                phase=phase,
                condition=condition,
                expected_state_digest=state_digest,
            )
            if errors:
                rows.append({
                    "condition": condition,
                    "status": "NOT_ASSESSED",
                    "reason": "INVALID_EVIDENCE_BINDING",
                    "errors": errors,
                })
                continue
            outcome = record["outcome"]
            rows.append({
                "condition": condition,
                "status": {
                    "SATISFIED": "CLAIMED_SATISFIED",
                    "NOT_SATISFIED": "CLAIMED_NOT_SATISFIED",
                    "UNKNOWN": "UNKNOWN",
                }[outcome],
                "evidence_ref": record["evidence_ref"],
                "evidence_digest": record["evidence_digest"],
            })
        return rows

    pre = evaluate(
        plan["preconditions"], precondition_evidence,
        "PRECONDITION", plan["source_state_digest"],
    )
    post = evaluate(
        plan["postconditions"], postcondition_evidence,
        "POSTCONDITION", plan["target_state_digest"],
    )

    def phase_status(rows):
        statuses = {row["status"] for row in rows}
        if "CLAIMED_NOT_SATISFIED" in statuses:
            return "CLAIMED_NOT_SATISFIED"
        if "NOT_ASSESSED" in statuses:
            return "NOT_ASSESSED"
        if "UNKNOWN" in statuses:
            return "UNKNOWN"
        return "CLAIMED_SATISFIED"

    return {
        "schema": "imia.tga.condition-evaluation.v1",
        "plan_id": plan["plan_id"],
        "plan_digest": plan["plan_digest"],
        "preconditions": {
            "status": phase_status(pre),
            "conditions": pre,
        },
        "postconditions": {
            "status": phase_status(post),
            "conditions": post,
        },
        "evidence_authenticity": "NOT_ASSESSED",
        "evidence_truth": "NOT_ESTABLISHED",
        "independent_verification": "NOT_PERFORMED",
        "execution": "NOT_AUTHORIZED",
        "authorization": "NOT_REQUESTED",
        "gap_closure": "NOT_AUTHORIZED",
        "interpretation": (
            "CLAIMED_SATISFIED reports only the outcome declared in a "
            "digest-consistent, plan- and state-bound evidence envelope. "
            "Digest consistency is not source authentication, evidence truth, "
            "independent verification, or proof that a condition holds."
        ),
    }
