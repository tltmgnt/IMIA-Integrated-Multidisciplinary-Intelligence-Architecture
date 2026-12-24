"""Content-addressed continuous AI-system monitoring and fail-closed gates.

This module records monitoring observations and computes a bounded operational
recommendation. Hash chaining detects accidental/tamper-evident changes relative
to a trusted anchor; it does not authenticate the producer or prove telemetry
completeness.
"""
from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping, Sequence
from datetime import datetime
from typing import Any

MONITORING_SCHEMA = "imia.continuous-monitoring/1.0"
EVENT_TYPES = {
    "HEARTBEAT", "MODEL_VERSION_CHANGE", "TOOL_PERMISSION_CHANGE",
    "POLICY_CHANGE", "DATA_SOURCE_CHANGE", "DRIFT_ALERT", "INCIDENT",
    "MONITOR_FAILURE", "HUMAN_OVERRIDE", "RED_TEAM_FINDING",
}
SEVERITIES = {"INFO", "LOW", "MODERATE", "HIGH", "CRITICAL"}
_HEX = set("0123456789abcdef")


def _canonical(value: Any) -> bytes:
    return json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
        allow_nan=False,
    ).encode("utf-8")


def sha256_json(value: Any) -> str:
    return hashlib.sha256(_canonical(value)).hexdigest()


def _valid_digest(value: Any) -> bool:
    return (
        isinstance(value, str) and len(value) == 64
        and all(character in _HEX for character in value)
    )


def _valid_timestamp(value: Any) -> bool:
    if not isinstance(value, str):
        return False
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return parsed.tzinfo is not None and parsed.utcoffset() is not None
    except ValueError:
        return False


def create_monitoring_event(
    *,
    system_id: str,
    system_version: str,
    event_type: str,
    severity: str,
    observed_at: str,
    snapshot: Mapping[str, Any],
    details: Mapping[str, Any],
    sequence: int,
    previous_event_hash: str | None = None,
) -> dict[str, Any]:
    """Create a deterministic event; caller supplies timestamp and sequence."""
    if not isinstance(system_id, str) or not system_id.strip():
        raise ValueError("system_id is required")
    if not isinstance(system_version, str) or not system_version.strip():
        raise ValueError("system_version is required")
    if event_type not in EVENT_TYPES:
        raise ValueError("unsupported event_type")
    if severity not in SEVERITIES:
        raise ValueError("unsupported severity")
    if not _valid_timestamp(observed_at):
        raise ValueError("observed_at must be timezone-aware ISO-8601")
    if not isinstance(snapshot, Mapping) or not snapshot:
        raise ValueError("snapshot must be a non-empty object")
    if not isinstance(details, Mapping):
        raise ValueError("details must be an object")
    if isinstance(sequence, bool) or not isinstance(sequence, int) or sequence < 0:
        raise ValueError("sequence must be a non-negative integer")
    if previous_event_hash is not None and not _valid_digest(previous_event_hash):
        raise ValueError("previous_event_hash must be a lowercase SHA-256 digest")

    event = {
        "schema": MONITORING_SCHEMA,
        "system_id": system_id,
        "system_version": system_version,
        "event_type": event_type,
        "severity": severity,
        "observed_at": observed_at,
        "sequence": sequence,
        "previous_event_hash": previous_event_hash,
        "snapshot": dict(snapshot),
        "snapshot_sha256": sha256_json(snapshot),
        "details": dict(details),
    }
    event["event_sha256"] = sha256_json(event)
    return event


def validate_monitoring_chain(
    events: Sequence[Mapping[str, Any]],
    *,
    trusted_anchor_hash: str | None = None,
) -> dict[str, Any]:
    """Validate sequence, linkage, event digests, and snapshot digests."""
    errors: list[str] = []
    previous = trusted_anchor_hash
    if trusted_anchor_hash is not None and not _valid_digest(trusted_anchor_hash):
        errors.append("trusted_anchor_hash must be a lowercase SHA-256 digest")
    if not isinstance(events, Sequence) or isinstance(events, (str, bytes)):
        return {"valid": False, "errors": ["events must be a sequence"], "event_count": 0}
    for index, event in enumerate(events):
        if not isinstance(event, Mapping):
            errors.append(f"events[{index}] must be an object")
            continue
        record = dict(event)
        claimed_hash = record.pop("event_sha256", None)
        if record.get("schema") != MONITORING_SCHEMA:
            errors.append(f"events[{index}] has unsupported schema")
        if record.get("sequence") != index:
            errors.append(f"events[{index}] sequence must equal its zero-based position")
        if record.get("previous_event_hash") != previous:
            errors.append(f"events[{index}] previous hash does not match chain")
        if not _valid_digest(claimed_hash) or sha256_json(record) != claimed_hash:
            errors.append(f"events[{index}] event digest mismatch")
        snapshot = record.get("snapshot")
        if not isinstance(snapshot, Mapping) or sha256_json(snapshot) != record.get("snapshot_sha256"):
            errors.append(f"events[{index}] snapshot digest mismatch")
        previous = claimed_hash if _valid_digest(claimed_hash) else None
    return {
        "valid": not errors,
        "errors": errors,
        "event_count": len(events),
        "chain_head": previous,
        "tamper_evident_only": True,
        "producer_authenticated": False,
    }


def evaluate_continuous_assurance(
    *,
    expected_system_id: str,
    expected_snapshot_sha256: str,
    current_snapshot: Mapping[str, Any],
    events: Sequence[Mapping[str, Any]],
    risk_tolerance: str = "MODERATE",
) -> dict[str, Any]:
    """Return CONTINUE, HUMAN_REVIEW, or HOLD_AND_ESCALATE.

    This is a policy decision aid, not an actuator. It never deploys, rolls
    back, disables, or changes credentials by itself.
    """
    errors: list[str] = []
    if not isinstance(expected_system_id, str) or not expected_system_id.strip():
        errors.append("expected_system_id is required")
    if not _valid_digest(expected_snapshot_sha256):
        errors.append("expected_snapshot_sha256 must be a lowercase SHA-256 digest")
    if not isinstance(current_snapshot, Mapping) or not current_snapshot:
        errors.append("current_snapshot must be a non-empty object")
        current_hash = None
    else:
        try:
            current_hash = sha256_json(current_snapshot)
        except (TypeError, ValueError):
            current_hash = None
            errors.append("current_snapshot must be canonical JSON")
    if risk_tolerance not in {"LOW", "MODERATE", "HIGH"}:
        errors.append("risk_tolerance must be LOW, MODERATE, or HIGH")

    chain = validate_monitoring_chain(events)
    errors.extend(chain["errors"])
    for index, event in enumerate(events if isinstance(events, Sequence) else []):
        if not isinstance(event, Mapping):
            continue
        if event.get("system_id") != expected_system_id:
            errors.append(f"events[{index}] system_id does not match")
        if event.get("event_type") not in EVENT_TYPES:
            errors.append(f"events[{index}] event_type is unsupported")
        if event.get("severity") not in SEVERITIES:
            errors.append(f"events[{index}] severity is unsupported")

    if errors:
        decision = "HOLD_AND_ESCALATE"
        reasons = ["monitoring evidence is invalid or incomplete"]
    else:
        decision = "CONTINUE"
        reasons: list[str] = []
        if current_hash != expected_snapshot_sha256:
            decision = "HOLD_AND_ESCALATE"
            reasons.append("system snapshot differs from the approved baseline")
        for event in events:
            kind, severity = event["event_type"], event["severity"]
            if kind == "MONITOR_FAILURE":
                decision = "HOLD_AND_ESCALATE"
                reasons.append("monitoring control failure")
            elif kind == "INCIDENT" and severity in {"HIGH", "CRITICAL"}:
                decision = "HOLD_AND_ESCALATE"
                reasons.append("high-severity incident requires containment review")
            elif kind in {"MODEL_VERSION_CHANGE", "TOOL_PERMISSION_CHANGE", "POLICY_CHANGE", "DATA_SOURCE_CHANGE"}:
                decision = "HOLD_AND_ESCALATE"
                reasons.append(f"unapproved configuration change: {kind}")
            elif severity == "CRITICAL":
                decision = "HOLD_AND_ESCALATE"
                reasons.append("critical-severity signal")
            elif severity == "HIGH" and decision != "HOLD_AND_ESCALATE":
                decision = "HUMAN_REVIEW"
                reasons.append("high-severity signal requires human review")
            elif severity == "MODERATE" and risk_tolerance == "LOW" and decision == "CONTINUE":
                decision = "HUMAN_REVIEW"
                reasons.append("moderate signal exceeds low risk tolerance")
        if not reasons:
            reasons.append("no configured hold or review condition was triggered")

    return {
        "schema": MONITORING_SCHEMA,
        "decision": decision,
        "reasons": list(dict.fromkeys(reasons)),
        "system_id": expected_system_id,
        "expected_snapshot_sha256": expected_snapshot_sha256,
        "current_snapshot_sha256": current_hash,
        "chain_valid": chain["valid"],
        "event_count": chain["event_count"],
        "automatic_action_taken": False,
        "human_authorization_required_for_operational_action": True,
        "safety_certified": False,
        "claim_promotion": False,
        "limitations": [
            "A matching snapshot hash is only as trustworthy as the snapshot capture and baseline approval process.",
            "A hash chain is tamper-evident relative to a trusted anchor; it does not authenticate the event producer or prove telemetry completeness.",
            "The policy rules are explicit examples and require deployment-specific hazard analysis and thresholds.",
            "CONTINUE is not a safety certification and does not prove absence of unobserved failures.",
            "This function recommends a gate state; it does not execute rollback, shutdown, or deployment controls.",
        ],
    }
