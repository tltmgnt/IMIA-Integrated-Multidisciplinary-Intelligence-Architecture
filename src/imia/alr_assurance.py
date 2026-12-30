"""Runtime assurance primitives for IMIA-ALR Ω.

These checks are software controls. They do not replace hardware interlocks,
validated calibration procedures, institutional safety review, or metrology.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from hashlib import sha256
import json
import math
from typing import Any, Mapping


def _canonical(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def _digest(value: Any) -> str:
    return sha256(_canonical(value).encode("utf-8")).hexdigest()


def _timestamp(value: str, field_name: str) -> datetime:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field_name} must be a non-empty ISO-8601 timestamp")
    try:
        result = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError(f"{field_name} must be an ISO-8601 timestamp") from exc
    if result.tzinfo is None:
        raise ValueError(f"{field_name} must include a timezone")
    return result.astimezone(timezone.utc)


@dataclass(frozen=True)
class CalibrationCertificate:
    instrument_id: str
    calibration_id: str
    calibrated_at: str
    expires_at: str
    status: str
    approved_by: str
    method: str


@dataclass(frozen=True)
class Measurement:
    measurement_id: str
    sample_id: str
    instrument_id: str
    calibration_id: str
    name: str
    value: float
    unit: str
    uncertainty: float
    captured_at: str
    source_record_id: str


def validate_calibration(
    certificate: CalibrationCertificate,
    *,
    instrument_id: str,
    calibration_id: str,
    at: datetime | None = None,
) -> list[str]:
    errors: list[str] = []
    for name in ("instrument_id", "calibration_id", "approved_by", "method"):
        if not isinstance(getattr(certificate, name), str) or not getattr(certificate, name).strip():
            errors.append(f"calibration {name} is required")
    if certificate.instrument_id != instrument_id:
        errors.append("calibration instrument_id does not match measurement")
    if certificate.calibration_id != calibration_id:
        errors.append("calibration_id does not match measurement")
    if certificate.status != "valid":
        errors.append("calibration status must be valid")
    try:
        calibrated = _timestamp(certificate.calibrated_at, "calibrated_at")
        expires = _timestamp(certificate.expires_at, "expires_at")
        current = at or datetime.now(timezone.utc)
        if current.tzinfo is None:
            raise ValueError("validation time must be timezone-aware")
        current = current.astimezone(timezone.utc)
        if expires <= calibrated:
            errors.append("calibration expiry must follow calibration time")
        if calibrated > current:
            errors.append("calibration timestamp is in the future")
        if expires <= current:
            errors.append("calibration certificate is expired")
    except ValueError as exc:
        errors.append(str(exc))
    return errors


def validate_measurement(
    measurement: Measurement,
    certificate: CalibrationCertificate,
    *,
    expected_sample_ids: set[str] | None = None,
    at: datetime | None = None,
) -> dict[str, Any]:
    """Validate measurement structure, provenance links, units and calibration."""
    errors: list[str] = []
    for name in (
        "measurement_id", "sample_id", "instrument_id", "calibration_id",
        "name", "unit", "source_record_id",
    ):
        value = getattr(measurement, name, None)
        if not isinstance(value, str) or not value.strip():
            errors.append(f"measurement {name} is required")
    for name in ("value", "uncertainty"):
        value = getattr(measurement, name, None)
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
            errors.append(f"measurement {name} must be finite numeric data")
    if (isinstance(measurement.uncertainty, (int, float))
            and not isinstance(measurement.uncertainty, bool)
            and math.isfinite(measurement.uncertainty)
            and measurement.uncertainty < 0):
        errors.append("measurement uncertainty must be non-negative")
    try:
        captured = _timestamp(measurement.captured_at, "captured_at")
        current = at or datetime.now(timezone.utc)
        if current.tzinfo is None:
            raise ValueError("validation time must be timezone-aware")
        if captured > current.astimezone(timezone.utc):
            errors.append("measurement timestamp is in the future")
        errors.extend(validate_calibration(
            certificate,
            instrument_id=measurement.instrument_id,
            calibration_id=measurement.calibration_id,
            at=captured,
        ))
    except ValueError as exc:
        errors.append(str(exc))
    if expected_sample_ids is not None and measurement.sample_id not in expected_sample_ids:
        errors.append("measurement sample_id is not declared by the experiment")
    digest_payload = {
        "measurement_id": measurement.measurement_id,
        "sample_id": measurement.sample_id,
        "instrument_id": measurement.instrument_id,
        "calibration_id": measurement.calibration_id,
        "name": measurement.name,
        "value": measurement.value if isinstance(measurement.value, (str, int, float, bool, type(None))) else repr(measurement.value),
        "unit": measurement.unit,
        "uncertainty": measurement.uncertainty if isinstance(measurement.uncertainty, (str, int, float, bool, type(None))) else repr(measurement.uncertainty),
        "captured_at": measurement.captured_at,
        "source_record_id": measurement.source_record_id,
    }
    try:
        measurement_digest = _digest(digest_payload)
    except (TypeError, ValueError):
        measurement_digest = None
    return {
        "valid": not errors,
        "errors": errors,
        "measurement_digest": measurement_digest,
        "evidence_status": "PROVENANCE_VALIDATED" if not errors else "REJECTED",
        "limitations": [
            "Validation checks declared metadata and timestamps only.",
            "It does not authenticate the instrument, calibration authority, operator, or raw data.",
            "It does not establish measurement accuracy or scientific validity.",
        ],
    }


def validate_adapter_contract(adapter: Any) -> dict[str, Any]:
    """Static conformance check; deliberately does not invoke adapter.execute()."""
    errors: list[str] = []
    mode = getattr(adapter, "execution_mode", None)
    if mode not in {"simulation", "physical"}:
        errors.append("execution_mode must be simulation or physical")
    for name in ("adapter_id", "adapter_version"):
        value = getattr(adapter, name, None)
        if not isinstance(value, str) or not value.strip():
            errors.append(f"{name} must be a non-empty string")
    if not callable(getattr(adapter, "execute", None)):
        errors.append("execute must be callable")
    if not callable(getattr(adapter, "health_check", None)):
        errors.append("health_check must be callable")
    if not callable(getattr(adapter, "emergency_stop", None)):
        errors.append("emergency_stop must be callable")
    return {
        "conformant": not errors,
        "execution_mode": mode,
        "errors": errors,
        "note": "Static interface conformance only; no device was contacted.",
    }


@dataclass(frozen=True)
class SensorReading:
    sensor_id: str
    metric: str
    value: float
    unit: str
    captured_at: str
    interlock_state: str = "clear"


@dataclass(frozen=True)
class MonitorPolicy:
    max_reading_age_seconds: float
    limits: Mapping[str, tuple[float | None, float | None]] = field(default_factory=dict)
    require_clear_interlock: bool = True


def evaluate_monitoring_reading(
    reading: SensorReading,
    policy: MonitorPolicy,
    *,
    now: datetime | None = None,
) -> dict[str, Any]:
    """Return a fail-closed disposition for stale, invalid, or out-of-bound data."""
    faults: list[str] = []
    if not isinstance(reading.sensor_id, str) or not reading.sensor_id.strip():
        faults.append("SENSOR_ID_MISSING")
    if not isinstance(reading.metric, str) or not reading.metric.strip():
        faults.append("METRIC_MISSING")
    if isinstance(reading.value, bool) or not isinstance(reading.value, (int, float)) or not math.isfinite(reading.value):
        faults.append("READING_NONFINITE")
    if (not isinstance(policy.max_reading_age_seconds, (int, float))
            or isinstance(policy.max_reading_age_seconds, bool)
            or not math.isfinite(policy.max_reading_age_seconds)
            or policy.max_reading_age_seconds < 0):
        faults.append("INVALID_FRESHNESS_POLICY")
    try:
        captured = _timestamp(reading.captured_at, "captured_at")
        current = now or datetime.now(timezone.utc)
        if current.tzinfo is None:
            raise ValueError("monitor time must be timezone-aware")
        age = (current.astimezone(timezone.utc) - captured).total_seconds()
        if age < 0:
            faults.append("READING_FROM_FUTURE")
        elif (isinstance(policy.max_reading_age_seconds, (int, float))
              and not isinstance(policy.max_reading_age_seconds, bool)
              and math.isfinite(policy.max_reading_age_seconds)
              and age > policy.max_reading_age_seconds):
            faults.append("STALE_SENSOR_READING")
    except ValueError:
        age = None
        faults.append("INVALID_SENSOR_TIMESTAMP")
    if policy.require_clear_interlock and reading.interlock_state != "clear":
        faults.append("INTERLOCK_NOT_CLEAR")
    bounds = policy.limits.get(reading.metric)
    if bounds is not None:
        valid_bounds = (
            isinstance(bounds, (tuple, list)) and len(bounds) == 2
            and all(item is None or (
                isinstance(item, (int, float)) and not isinstance(item, bool)
                and math.isfinite(item)
            ) for item in bounds)
        )
        if not valid_bounds:
            faults.append("INVALID_METRIC_LIMITS")
        elif isinstance(reading.value, (int, float)) and not isinstance(reading.value, bool) and math.isfinite(reading.value):
            lower, upper = bounds
            if lower is not None and reading.value < lower:
                faults.append("BELOW_LIMIT")
            if upper is not None and reading.value > upper:
                faults.append("ABOVE_LIMIT")
    return {
        "status": "SAFE_TO_CONTINUE" if not faults else "STOP_REQUIRED",
        "faults": sorted(set(faults)),
        "reading_age_seconds": round(age, 3) if age is not None else None,
        "automatic_hardware_action": False,
        "required_response": "operator_or_independent_controller_must_enforce_stop" if faults else "continue_monitoring",
    }


_ALLOWED_TRANSITIONS = {
    "CREATED": {"PREFLIGHT", "ABORTED"},
    "PREFLIGHT": {"READY", "FAILED", "ABORTED"},
    "READY": {"RUNNING", "ABORTED"},
    "RUNNING": {"PAUSED", "COMPLETED", "FAILED", "ABORTED"},
    "PAUSED": {"RUNNING", "FAILED", "ABORTED"},
    "COMPLETED": set(),
    "FAILED": set(),
    "ABORTED": set(),
}


@dataclass
class ExecutionStateMachine:
    """Append-only, hash-linked software state ledger with guarded transitions."""

    experiment_id: str
    state: str = "CREATED"
    events: list[dict[str, Any]] = field(default_factory=list)

    def __post_init__(self) -> None:
        if not isinstance(self.experiment_id, str) or not self.experiment_id.strip():
            raise ValueError("experiment_id is required")
        if self.state != "CREATED" or self.events:
            raise ValueError("state machine must start at CREATED with an empty event log")

    def transition(self, target: str, *, reason: str, actor: str) -> dict[str, Any]:
        if target not in _ALLOWED_TRANSITIONS.get(self.state, set()):
            raise ValueError(f"invalid execution transition: {self.state} -> {target}")
        if not isinstance(reason, str) or not reason.strip():
            raise ValueError("transition reason is required")
        if not isinstance(actor, str) or not actor.strip():
            raise ValueError("transition actor is required")
        previous = self.events[-1]["event_digest"] if self.events else "GENESIS"
        event = {
            "sequence": len(self.events) + 1,
            "experiment_id": self.experiment_id,
            "from": self.state,
            "to": target,
            "reason": reason,
            "actor": actor,
            "recorded_at": datetime.now(timezone.utc).isoformat(),
            "previous_digest": previous,
        }
        event["event_digest"] = _digest(event)
        self.events.append(event)
        self.state = target
        return dict(event)

    def verify_ledger(self) -> dict[str, Any]:
        errors: list[str] = []
        previous = "GENESIS"
        expected_state = "CREATED"
        for index, event in enumerate(self.events, start=1):
            payload = dict(event)
            claimed = payload.pop("event_digest", None)
            if claimed != _digest(payload):
                errors.append(f"event {index}: digest mismatch")
            if event.get("sequence") != index:
                errors.append(f"event {index}: sequence mismatch")
            if event.get("previous_digest") != previous:
                errors.append(f"event {index}: previous digest mismatch")
            if event.get("from") != expected_state or event.get("to") not in _ALLOWED_TRANSITIONS.get(expected_state, set()):
                errors.append(f"event {index}: invalid state chain")
            previous = claimed
            expected_state = event.get("to")
        if expected_state != self.state:
            errors.append("current state does not match ledger")
        return {"valid": not errors, "errors": errors, "state": self.state, "event_count": len(self.events)}
