"""Preregistered experiment contracts and blinded outcome custody receipts.

This v1 binds a recommendation to a frozen protocol, records caller-declared
execution receipts, and commits blinded outcomes without exposing their values.
It is an integrity contract, not an authenticated execution or blinding service.
"""
from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping
from typing import Any

PROTOCOL_SCHEMA = "imia.preregistered-experiment.v1"
RECEIPT_SCHEMA = "imia.experiment-execution-receipt.v1"
CUSTODY_SCHEMA = "imia.blinded-outcome-custody.v1"
ZERO_DIGEST = "0" * 64


def _canonical(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)


def _digest(value: Any) -> str:
    return hashlib.sha256(_canonical(value).encode("utf-8")).hexdigest()


def _required_text(value: Any, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} must be a non-empty string")
    return value


def create_preregistered_protocol(
    *,
    protocol_id: str,
    version: str,
    research_question: str,
    experiment_id: str,
    hypothesis_ids: list[str],
    primary_outcome: str,
    outcome_space: list[str],
    analysis_plan: str,
    inclusion_criteria: str,
    exclusion_criteria: str,
    stopping_rule: str,
    blinding_plan: str,
    preregistered_at: str,
) -> dict[str, Any]:
    """Freeze an explicit protocol contract before recording execution."""
    for field, value in (
        ("protocol_id", protocol_id), ("version", version),
        ("research_question", research_question), ("experiment_id", experiment_id),
        ("primary_outcome", primary_outcome), ("analysis_plan", analysis_plan),
        ("inclusion_criteria", inclusion_criteria), ("exclusion_criteria", exclusion_criteria),
        ("stopping_rule", stopping_rule), ("blinding_plan", blinding_plan),
        ("preregistered_at", preregistered_at),
    ):
        _required_text(value, field)
    if not isinstance(hypothesis_ids, list) or not hypothesis_ids or any(
        not isinstance(item, str) or not item.strip() for item in hypothesis_ids
    ):
        raise ValueError("hypothesis_ids must be a non-empty list of non-empty strings")
    if len(hypothesis_ids) != len(set(hypothesis_ids)):
        raise ValueError("hypothesis_ids must be unique")
    if not isinstance(outcome_space, list) or not outcome_space or any(
        not isinstance(item, str) or not item.strip() for item in outcome_space
    ):
        raise ValueError("outcome_space must be a non-empty list of non-empty strings")
    if len(outcome_space) != len(set(outcome_space)):
        raise ValueError("outcome_space values must be unique")
    protocol = {
        "schema": PROTOCOL_SCHEMA, "protocol_id": protocol_id, "version": version,
        "research_question": research_question, "experiment_id": experiment_id,
        "hypothesis_ids": sorted(hypothesis_ids), "primary_outcome": primary_outcome,
        "outcome_space": sorted(outcome_space), "analysis_plan": analysis_plan,
        "inclusion_criteria": inclusion_criteria, "exclusion_criteria": exclusion_criteria,
        "stopping_rule": stopping_rule, "blinding_plan": blinding_plan,
        "preregistered_at": preregistered_at,
    }
    protocol["protocol_digest"] = _digest(protocol)
    return protocol


def verify_preregistered_protocol(protocol: Mapping[str, Any]) -> dict[str, Any]:
    """Verify a protocol's content digest; this does not prove its timestamp."""
    if not isinstance(protocol, Mapping):
        return {"valid": False, "errors": ["protocol must be a mapping"]}
    payload = dict(protocol)
    claimed = payload.pop("protocol_digest", None)
    errors = []
    if payload.get("schema") != PROTOCOL_SCHEMA:
        errors.append("unsupported protocol schema")
    try:
        if not isinstance(claimed, str) or _digest(payload) != claimed:
            errors.append("protocol digest mismatch")
    except (TypeError, ValueError):
        errors.append("protocol contains non-canonical JSON values")
    return {"valid": not errors, "errors": errors, "protocol_digest": claimed}


def create_experiment_execution_receipt(
    *,
    protocol: Mapping[str, Any],
    recommendation: Mapping[str, Any],
    execution_id: str,
    executor_id: str,
    authorization_id: str,
    started_at: str,
    completed_at: str,
    execution_environment_digest: str,
) -> dict[str, Any]:
    """Bind a caller-declared execution to a verified protocol and recommendation."""
    verified = verify_preregistered_protocol(protocol)
    if not verified["valid"]:
        raise ValueError("protocol verification failed: " + "; ".join(verified["errors"]))
    for field, value in (
        ("execution_id", execution_id), ("executor_id", executor_id),
        ("authorization_id", authorization_id), ("started_at", started_at),
        ("completed_at", completed_at), ("execution_environment_digest", execution_environment_digest),
    ):
        _required_text(value, field)
    if not isinstance(recommendation, Mapping):
        raise TypeError("recommendation must be a mapping")
    if recommendation.get("experiment_id") != protocol.get("experiment_id"):
        raise ValueError("recommendation experiment does not match preregistered protocol")
    if recommendation.get("selection_status") != "RECOMMENDED_NOT_EXECUTED":
        raise ValueError("recommendation must be an unexecuted active-learning recommendation")
    recommendation_digest = _digest(dict(recommendation))
    receipt = {
        "schema": RECEIPT_SCHEMA, "execution_id": execution_id,
        "protocol_digest": protocol["protocol_digest"],
        "experiment_id": protocol["experiment_id"],
        "recommendation_digest": recommendation_digest,
        "executor_id": executor_id, "authorization_id": authorization_id,
        "started_at": started_at, "completed_at": completed_at,
        "execution_environment_digest": execution_environment_digest,
        "execution_attested_by_platform": False,
        "measurement_validated": False,
    }
    receipt["receipt_digest"] = _digest(receipt)
    return receipt


def create_blinded_outcome_custody_receipt(
    *,
    protocol: Mapping[str, Any],
    execution_receipt: Mapping[str, Any],
    outcome_payload: Any,
    opaque_custody_reference: str,
    custodian_id: str,
    received_at: str,
) -> dict[str, Any]:
    """Commit to an outcome while excluding the outcome value from the receipt.

    The custodian must retain the payload separately. The opaque reference is a
    caller-provided locator, not an access-control mechanism.
    """
    verified_protocol = verify_preregistered_protocol(protocol)
    if not verified_protocol["valid"]:
        raise ValueError("protocol verification failed")
    if not isinstance(execution_receipt, Mapping):
        raise TypeError("execution_receipt must be a mapping")
    receipt_payload = dict(execution_receipt)
    claimed_receipt_digest = receipt_payload.pop("receipt_digest", None)
    if (execution_receipt.get("schema") != RECEIPT_SCHEMA
            or not isinstance(claimed_receipt_digest, str)
            or _digest(receipt_payload) != claimed_receipt_digest):
        raise ValueError("execution receipt digest or schema is invalid")
    if execution_receipt.get("protocol_digest") != protocol.get("protocol_digest"):
        raise ValueError("execution receipt belongs to a different protocol")
    if execution_receipt.get("experiment_id") != protocol.get("experiment_id"):
        raise ValueError("execution receipt experiment does not match protocol")
    for field, value in (
        ("opaque_custody_reference", opaque_custody_reference),
        ("custodian_id", custodian_id), ("received_at", received_at),
    ):
        _required_text(value, field)
    outcome_digest = _digest(outcome_payload)
    receipt = {
        "schema": CUSTODY_SCHEMA,
        "protocol_digest": protocol["protocol_digest"],
        "execution_receipt_digest": claimed_receipt_digest,
        "opaque_custody_reference": opaque_custody_reference,
        "custodian_id": custodian_id,
        "received_at": received_at,
        "outcome_commitment_sha256": outcome_digest,
        "outcome_value_disclosed": False,
        "blinding_enforced_by_platform": False,
        "source_authenticity_established": False,
        "measurement_validated": False,
    }
    receipt["receipt_digest"] = _digest(receipt)
    return receipt


def verify_custody_receipt(
    receipt: Mapping[str, Any],
    *,
    outcome_payload: Any | None = None,
) -> dict[str, Any]:
    """Verify receipt integrity and optionally check a separately held payload."""
    if not isinstance(receipt, Mapping):
        return {"valid": False, "errors": ["receipt must be a mapping"]}
    payload = dict(receipt)
    claimed = payload.pop("receipt_digest", None)
    errors = []
    if payload.get("schema") != CUSTODY_SCHEMA:
        errors.append("unsupported custody receipt schema")
    try:
        if not isinstance(claimed, str) or _digest(payload) != claimed:
            errors.append("custody receipt digest mismatch")
        if outcome_payload is not None and _digest(outcome_payload) != payload.get("outcome_commitment_sha256"):
            errors.append("outcome payload does not match custody commitment")
    except (TypeError, ValueError):
        errors.append("receipt or outcome contains non-canonical JSON values")
    return {
        "valid": not errors, "errors": errors, "receipt_digest": claimed,
        "outcome_payload_checked": outcome_payload is not None,
        "outcome_value_disclosed": False,
        "scientific_truth_established": False,
    }


class BlindedOutcomeCustodyLedger:
    """Append-only in-memory chain of custody commitments (not durable storage)."""

    def __init__(self) -> None:
        self._events: list[dict[str, Any]] = []

    def append(self, receipt: Mapping[str, Any]) -> dict[str, Any]:
        verified = verify_custody_receipt(receipt)
        if not verified["valid"]:
            raise ValueError("invalid custody receipt: " + "; ".join(verified["errors"]))
        previous = self._events[-1]["event_digest"] if self._events else ZERO_DIGEST
        event = {
            "sequence": len(self._events),
            "previous_digest": previous,
            "receipt": dict(receipt),
        }
        event["event_digest"] = _digest(event)
        self._events.append(event)
        return json.loads(_canonical(event))

    def verify(self) -> dict[str, Any]:
        previous = ZERO_DIGEST
        errors = []
        for index, event in enumerate(self._events):
            payload = dict(event)
            claimed = payload.pop("event_digest", None)
            if event.get("sequence") != index or event.get("previous_digest") != previous:
                errors.append(f"custody event {index} sequence or link mismatch")
            if not isinstance(claimed, str) or _digest(payload) != claimed:
                errors.append(f"custody event {index} digest mismatch")
            if not verify_custody_receipt(event.get("receipt", {}))["valid"]:
                errors.append(f"custody event {index} contains invalid receipt")
            previous = claimed if isinstance(claimed, str) else ""
        return {
            "valid": not errors, "errors": errors, "event_count": len(self._events),
            "head_digest": previous, "durable": False,
            "independent_retention_established": False,
        }

    def events(self) -> list[dict[str, Any]]:
        return json.loads(_canonical(self._events))
