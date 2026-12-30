"""IMIA-ALR laboratory integration primitives.

This module composes instrument adapter contracts, deterministic digital-twin
transitions, conflict-aware scheduling, fail-closed interlocks, externally
verified human authorization receipts, and measurement provenance envelopes.

The bundled adapter is simulation-only. Physical adapter dispatch is blocked
until a separately reviewed host integration supplies authenticated approval,
independent hardware interlocks, and device-specific validation.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from hashlib import sha256
import json
import math
from typing import Any, Callable, Mapping, Protocol, Sequence


SCHEMA = "imia.alr-laboratory-integration/1.0"


def _canonical(value: Any) -> bytes:
    return json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
        allow_nan=False,
    ).encode("utf-8")


def _digest(value: Any) -> str:
    return sha256(_canonical(value)).hexdigest()


def _text(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _finite(value: Any) -> bool:
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and math.isfinite(value)
    )


def _utc(value: str, field_name: str) -> datetime:
    if not _text(value):
        raise ValueError(f"{field_name} must be a non-empty ISO-8601 timestamp")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError(f"{field_name} must be an ISO-8601 timestamp") from exc
    if parsed.tzinfo is None:
        raise ValueError(f"{field_name} must include a timezone")
    return parsed.astimezone(timezone.utc)


@dataclass(frozen=True)
class TwinVariable:
    name: str
    value: float
    unit: str
    uncertainty: float = 0.0
    lower_bound: float | None = None
    upper_bound: float | None = None
    process_noise_per_sqrt_second: float = 0.0

    def validate(self) -> list[str]:
        errors: list[str] = []
        if not _text(self.name) or not _text(self.unit):
            errors.append("twin variable name and unit are required")
        if not _finite(self.value):
            errors.append(f"{self.name}: value must be finite")
        if not _finite(self.uncertainty) or self.uncertainty < 0:
            errors.append(f"{self.name}: uncertainty must be finite and non-negative")
        if (not _finite(self.process_noise_per_sqrt_second)
                or self.process_noise_per_sqrt_second < 0):
            errors.append(f"{self.name}: process noise must be finite and non-negative")
        for label, bound in (("lower_bound", self.lower_bound),
                             ("upper_bound", self.upper_bound)):
            if bound is not None and not _finite(bound):
                errors.append(f"{self.name}: {label} must be finite")
        if (self.lower_bound is not None and self.upper_bound is not None
                and self.lower_bound > self.upper_bound):
            errors.append(f"{self.name}: lower_bound exceeds upper_bound")
        if _finite(self.value):
            if self.lower_bound is not None and self.value < self.lower_bound:
                errors.append(f"{self.name}: value is below lower_bound")
            if self.upper_bound is not None and self.value > self.upper_bound:
                errors.append(f"{self.name}: value is above upper_bound")
        return errors


@dataclass(frozen=True)
class TwinSnapshot:
    system_id: str
    revision: int
    captured_at: str
    variables: Mapping[str, TwinVariable]
    model_id: str
    assumptions: tuple[str, ...] = ()

    def validate(self) -> list[str]:
        errors: list[str] = []
        if not _text(self.system_id) or not _text(self.model_id):
            errors.append("digital twin system_id and model_id are required")
        if isinstance(self.revision, bool) or not isinstance(self.revision, int) or self.revision < 0:
            errors.append("digital twin revision must be a non-negative integer")
        try:
            _utc(self.captured_at, "captured_at")
        except ValueError as exc:
            errors.append(str(exc))
        if not isinstance(self.variables, Mapping) or not self.variables:
            errors.append("digital twin requires at least one state variable")
        else:
            for key, variable in self.variables.items():
                if not isinstance(variable, TwinVariable):
                    errors.append(f"{key}: expected TwinVariable")
                    continue
                if key != variable.name:
                    errors.append(f"{key}: mapping key must equal variable name")
                errors.extend(variable.validate())
        return errors

    @property
    def snapshot_digest(self) -> str:
        return _digest({
            "system_id": self.system_id,
            "revision": self.revision,
            "captured_at": self.captured_at,
            "model_id": self.model_id,
            "variables": {
                name: {
                    "value": item.value, "unit": item.unit,
                    "uncertainty": item.uncertainty,
                    "lower_bound": item.lower_bound,
                    "upper_bound": item.upper_bound,
                    "process_noise_per_sqrt_second": item.process_noise_per_sqrt_second,
                }
                for name, item in sorted(self.variables.items())
            },
            "assumptions": list(self.assumptions),
        })


@dataclass(frozen=True)
class TwinTransition:
    next_snapshot: TwinSnapshot
    input_digest: str
    transition_digest: str
    limitations: tuple[str, ...]


def advance_digital_twin(
    snapshot: TwinSnapshot,
    *,
    rates_per_second: Mapping[str, float],
    elapsed_seconds: float,
    at: datetime | None = None,
) -> TwinTransition:
    """Apply an explicit Euler state transition with uncertainty propagation.

    Rates are caller-supplied model inputs. This is a bounded deterministic
    model update, not a validated physical process model.
    """
    errors = snapshot.validate()
    if errors:
        raise ValueError("invalid twin snapshot: " + "; ".join(errors))
    if not _finite(elapsed_seconds) or elapsed_seconds <= 0 or elapsed_seconds > 86400:
        raise ValueError("elapsed_seconds must be finite and in (0, 86400]")
    if not isinstance(rates_per_second, Mapping):
        raise TypeError("rates_per_second must be a mapping")
    unknown = set(rates_per_second) - set(snapshot.variables)
    missing = set(snapshot.variables) - set(rates_per_second)
    if unknown or missing:
        raise ValueError(f"rate keys mismatch; unknown={sorted(unknown)}, missing={sorted(missing)}")
    now = at or datetime.now(timezone.utc)
    if now.tzinfo is None:
        raise ValueError("transition time must be timezone-aware")
    next_variables: dict[str, TwinVariable] = {}
    for name, variable in snapshot.variables.items():
        rate = rates_per_second[name]
        if not _finite(rate):
            raise ValueError(f"{name}: transition rate must be finite")
        value = variable.value + float(rate) * elapsed_seconds
        uncertainty = math.sqrt(
            variable.uncertainty ** 2
            + (variable.process_noise_per_sqrt_second * math.sqrt(elapsed_seconds)) ** 2
        )
        updated = TwinVariable(
            name=name, value=value, unit=variable.unit, uncertainty=uncertainty,
            lower_bound=variable.lower_bound, upper_bound=variable.upper_bound,
            process_noise_per_sqrt_second=variable.process_noise_per_sqrt_second,
        )
        variable_errors = updated.validate()
        if variable_errors:
            raise ValueError("digital twin transition violates state bounds: " + "; ".join(variable_errors))
        next_variables[name] = updated
    next_snapshot = TwinSnapshot(
        system_id=snapshot.system_id,
        revision=snapshot.revision + 1,
        captured_at=now.astimezone(timezone.utc).isoformat(),
        variables=next_variables,
        model_id=snapshot.model_id,
        assumptions=snapshot.assumptions + (
            "Euler transition with caller-supplied constant rates over the declared interval.",
        ),
    )
    input_payload = {
        "prior_snapshot_digest": snapshot.snapshot_digest,
        "rates_per_second": dict(rates_per_second),
        "elapsed_seconds": elapsed_seconds,
    }
    input_digest = _digest(input_payload)
    transition_digest = _digest({
        "input_digest": input_digest,
        "next_snapshot_digest": next_snapshot.snapshot_digest,
    })
    return TwinTransition(
        next_snapshot=next_snapshot,
        input_digest=input_digest,
        transition_digest=transition_digest,
        limitations=(
            "Model coefficients and rates are caller supplied, not empirically calibrated.",
            "Euler integration is an explicit numerical approximation.",
            "Uncertainty propagation assumes independent process-noise increments.",
            "A digital-twin prediction is not a physical measurement.",
        ),
    )


class InstrumentAdapter(Protocol):
    adapter_id: str
    adapter_version: str
    execution_mode: str

    def health_check(self) -> bool: ...
    def emergency_stop(self) -> None: ...
    def acquire(self, snapshot: TwinSnapshot, measurement_names: Sequence[str]) -> Mapping[str, Any]: ...


@dataclass
class SimulatedInstrumentAdapter:
    """Synthetic acquisition adapter; never opens a device or network socket."""

    adapter_id: str = "imia.simulated-instrument"
    adapter_version: str = "1.0"
    execution_mode: str = "simulation"
    stopped: bool = False

    def health_check(self) -> bool:
        return not self.stopped

    def emergency_stop(self) -> None:
        self.stopped = True

    def acquire(self, snapshot: TwinSnapshot, measurement_names: Sequence[str]) -> Mapping[str, Any]:
        if self.stopped:
            raise RuntimeError("simulated instrument is stopped")
        if snapshot.validate():
            raise ValueError("cannot acquire from an invalid digital twin")
        readings = []
        for name in measurement_names:
            if name not in snapshot.variables:
                raise ValueError(f"measurement variable not found in twin: {name}")
            variable = snapshot.variables[name]
            readings.append({
                "name": name, "value": variable.value, "unit": variable.unit,
                "uncertainty": variable.uncertainty,
                "status": "SYNTHETIC_TWIN_OUTPUT",
            })
        return {
            "adapter_id": self.adapter_id,
            "adapter_version": self.adapter_version,
            "execution_mode": "simulation",
            "synthetic": True,
            "twin_revision": snapshot.revision,
            "twin_digest": snapshot.snapshot_digest,
            "measurements": readings,
        }


class InstrumentAdapterRegistry:
    """Static adapter registry with a hard physical-dispatch deny boundary."""

    def __init__(self) -> None:
        self._adapters: dict[str, InstrumentAdapter] = {}

    def register(self, adapter: InstrumentAdapter) -> None:
        for field_name in ("adapter_id", "adapter_version"):
            if not _text(getattr(adapter, field_name, None)):
                raise ValueError(f"adapter {field_name} is required")
        if getattr(adapter, "execution_mode", None) not in {"simulation", "physical"}:
            raise ValueError("adapter execution_mode must be simulation or physical")
        for method in ("health_check", "emergency_stop", "acquire"):
            if not callable(getattr(adapter, method, None)):
                raise ValueError(f"adapter {method} must be callable")
        if adapter.adapter_id in self._adapters:
            raise ValueError(f"duplicate adapter_id: {adapter.adapter_id}")
        self._adapters[adapter.adapter_id] = adapter

    def acquire(
        self, adapter_id: str, snapshot: TwinSnapshot, measurement_names: Sequence[str]
    ) -> Mapping[str, Any]:
        if adapter_id not in self._adapters:
            raise KeyError(f"unknown instrument adapter: {adapter_id}")
        adapter = self._adapters[adapter_id]
        if adapter.execution_mode != "simulation":
            raise PermissionError(
                "physical adapter dispatch is disabled; a separately reviewed host "
                "integration and hardware safety case are required"
            )
        if not adapter.health_check():
            raise RuntimeError("instrument adapter health check failed")
        result = adapter.acquire(snapshot, measurement_names)
        if not isinstance(result, Mapping) or result.get("synthetic") is not True:
            raise ValueError("simulation adapter must return explicitly synthetic data")
        return dict(result)


@dataclass(frozen=True)
class ScheduleRequest:
    experiment_id: str
    instrument_ids: tuple[str, ...]
    starts_at: str
    ends_at: str
    priority: int = 0

    def validate(self) -> list[str]:
        errors: list[str] = []
        if not _text(self.experiment_id):
            errors.append("experiment_id is required")
        if not self.instrument_ids or any(not _text(x) for x in self.instrument_ids):
            errors.append("at least one non-empty instrument_id is required")
        if len(set(self.instrument_ids)) != len(self.instrument_ids):
            errors.append("instrument_ids must be unique")
        try:
            start, end = _utc(self.starts_at, "starts_at"), _utc(self.ends_at, "ends_at")
            if end <= start:
                errors.append("ends_at must follow starts_at")
        except ValueError as exc:
            errors.append(str(exc))
        if isinstance(self.priority, bool) or not isinstance(self.priority, int):
            errors.append("priority must be an integer")
        return errors


@dataclass
class ExperimentScheduler:
    """In-memory reservation planner; scheduling never starts an instrument."""

    reservations: list[dict[str, Any]] = field(default_factory=list)

    def schedule(self, request: ScheduleRequest) -> dict[str, Any]:
        errors = request.validate()
        if errors:
            raise ValueError("; ".join(errors))
        if any(item["experiment_id"] == request.experiment_id for item in self.reservations):
            raise ValueError("experiment already has a reservation")
        start, end = _utc(request.starts_at, "starts_at"), _utc(request.ends_at, "ends_at")
        for existing in self.reservations:
            if existing["status"] != "RESERVED":
                continue
            overlap = start < _utc(existing["ends_at"], "ends_at") and _utc(
                existing["starts_at"], "starts_at"
            ) < end
            shared = set(request.instrument_ids) & set(existing["instrument_ids"])
            if overlap and shared:
                raise RuntimeError(
                    "instrument scheduling conflict: " + ", ".join(sorted(shared))
                )
        reservation = {
            "experiment_id": request.experiment_id,
            "instrument_ids": list(request.instrument_ids),
            "starts_at": start.isoformat(),
            "ends_at": end.isoformat(),
            "priority": request.priority,
            "status": "RESERVED",
        }
        reservation["reservation_digest"] = _digest(reservation)
        self.reservations.append(reservation)
        self.reservations.sort(key=lambda item: (
            item["starts_at"], -item["priority"], item["experiment_id"]
        ))
        return dict(reservation)

    def cancel(self, experiment_id: str, *, at: datetime | None = None) -> dict[str, Any]:
        now = at or datetime.now(timezone.utc)
        if now.tzinfo is None:
            raise ValueError("cancellation time must be timezone-aware")
        for reservation in self.reservations:
            if reservation["experiment_id"] == experiment_id:
                if reservation["status"] != "RESERVED":
                    raise ValueError("only RESERVED experiments may be cancelled")
                if now.astimezone(timezone.utc) >= _utc(reservation["starts_at"], "starts_at"):
                    raise ValueError("reservation cannot be cancelled at or after its start")
                reservation["status"] = "CANCELLED"
                reservation["reservation_digest"] = _digest({
                    key: value for key, value in reservation.items()
                    if key != "reservation_digest"
                })
                return dict(reservation)
        raise KeyError(f"unknown experiment reservation: {experiment_id}")


@dataclass(frozen=True)
class InterlockReading:
    interlock_id: str
    metric: str
    value: float
    unit: str
    captured_at: str
    state: str = "clear"


@dataclass(frozen=True)
class InterlockPolicy:
    max_age_seconds: float
    limits: Mapping[str, tuple[float | None, float | None]] = field(default_factory=dict)
    required_interlocks: tuple[str, ...] = ()


def evaluate_safety_interlocks(
    readings: Sequence[InterlockReading],
    policy: InterlockPolicy,
    *,
    now: datetime | None = None,
) -> dict[str, Any]:
    """Return STOP_REQUIRED for missing, stale, tripped, or out-of-range signals."""
    faults: list[str] = []
    if not _finite(policy.max_age_seconds) or policy.max_age_seconds < 0:
        faults.append("INVALID_MAX_AGE_POLICY")
    by_id: dict[str, InterlockReading] = {}
    for reading in readings:
        if not _text(reading.interlock_id) or reading.interlock_id in by_id:
            faults.append("MISSING_OR_DUPLICATE_INTERLOCK_ID")
            continue
        by_id[reading.interlock_id] = reading
    for required in policy.required_interlocks:
        if required not in by_id:
            faults.append(f"MISSING_REQUIRED_INTERLOCK:{required}")
    current = now or datetime.now(timezone.utc)
    if current.tzinfo is None:
        raise ValueError("interlock evaluation time must be timezone-aware")
    for reading in by_id.values():
        if not _finite(reading.value):
            faults.append(f"NONFINITE_READING:{reading.interlock_id}")
        if reading.state != "clear":
            faults.append(f"INTERLOCK_NOT_CLEAR:{reading.interlock_id}")
        try:
            age = (current.astimezone(timezone.utc) - _utc(
                reading.captured_at, "interlock captured_at"
            )).total_seconds()
            if age < 0 or age > policy.max_age_seconds:
                faults.append(f"STALE_OR_FUTURE_READING:{reading.interlock_id}")
        except ValueError:
            faults.append(f"INVALID_TIMESTAMP:{reading.interlock_id}")
        bounds = policy.limits.get(reading.metric)
        if bounds is not None:
            if (not isinstance(bounds, (tuple, list)) or len(bounds) != 2
                    or any(x is not None and not _finite(x) for x in bounds)):
                faults.append(f"INVALID_LIMITS:{reading.metric}")
            elif _finite(reading.value):
                low, high = bounds
                if low is not None and reading.value < low:
                    faults.append(f"BELOW_LIMIT:{reading.metric}")
                if high is not None and reading.value > high:
                    faults.append(f"ABOVE_LIMIT:{reading.metric}")
    faults = sorted(set(faults))
    return {
        "status": "STOP_REQUIRED" if faults else "INTERLOCKS_CLEAR",
        "faults": faults,
        "hardware_interlock_enforced": False,
        "automatic_actuation": False,
        "note": "Software assessment only; physical safety circuits must independently enforce safe states.",
    }


@dataclass(frozen=True)
class AuthorizationReceipt:
    authorization_id: str
    approver_id: str
    experiment_id: str
    plan_digest: str
    scope: str
    issued_at: str
    expires_at: str
    nonce: str
    key_id: str
    signature: str

    def signed_payload(self) -> dict[str, str]:
        return {
            "authorization_id": self.authorization_id,
            "approver_id": self.approver_id,
            "experiment_id": self.experiment_id,
            "plan_digest": self.plan_digest,
            "scope": self.scope,
            "issued_at": self.issued_at,
            "expires_at": self.expires_at,
            "nonce": self.nonce,
            "key_id": self.key_id,
        }


@dataclass
class AuthorizationReceiptVerifier:
    """Host-injected signature verifier and one-time receipt consumer.

    The callback must validate the signature against an independently managed
    trust store. This class does not establish approver identity by itself.
    """

    verify_signature: Callable[[str, bytes, str], bool]
    consumed_ids: set[str] = field(default_factory=set)

    def verify_and_consume(
        self,
        receipt: AuthorizationReceipt,
        *,
        experiment_id: str,
        plan_digest: str,
        now: datetime | None = None,
    ) -> dict[str, Any]:
        errors: list[str] = []
        for name in ("authorization_id", "approver_id", "experiment_id", "scope",
                     "nonce", "key_id", "signature"):
            if not _text(getattr(receipt, name, None)):
                errors.append(f"authorization {name} is required")
        if receipt.experiment_id != experiment_id:
            errors.append("authorization experiment does not match")
        if receipt.plan_digest != plan_digest:
            errors.append("authorization plan digest does not match")
        if receipt.scope != "physical_lab_execution":
            errors.append("authorization scope must be physical_lab_execution")
        if receipt.authorization_id in self.consumed_ids:
            errors.append("authorization receipt has already been consumed")
        try:
            issued = _utc(receipt.issued_at, "issued_at")
            expires = _utc(receipt.expires_at, "expires_at")
            current = now or datetime.now(timezone.utc)
            if current.tzinfo is None:
                raise ValueError("authorization evaluation time must be timezone-aware")
            current = current.astimezone(timezone.utc)
            if expires <= issued:
                errors.append("authorization expiry must follow issue time")
            if issued > current:
                errors.append("authorization is not yet valid")
            if expires <= current:
                errors.append("authorization has expired")
        except ValueError as exc:
            errors.append(str(exc))
        if not errors:
            try:
                valid = self.verify_signature(
                    receipt.key_id, _canonical(receipt.signed_payload()), receipt.signature
                )
            except Exception:
                valid = False
            if not valid:
                errors.append("authorization signature is invalid or untrusted")
        if errors:
            return {"authorized": False, "errors": errors, "consumed": False}
        self.consumed_ids.add(receipt.authorization_id)
        return {
            "authorized": True,
            "errors": [],
            "consumed": True,
            "authorization_id": receipt.authorization_id,
            "approver_id": receipt.approver_id,
            "scope": receipt.scope,
            "plan_digest": receipt.plan_digest,
            "limitations": [
                "The injected verifier and trust store are external authorities.",
                "The in-memory consumed-ID set is not durable or rollback-resistant.",
                "This receipt does not replace institutional or hardware safety approval.",
            ],
        }


@dataclass(frozen=True)
class MeasurementProvenance:
    measurement_id: str
    experiment_id: str
    sample_id: str
    instrument_id: str
    instrument_serial: str
    instrument_firmware: str
    calibration_id: str
    calibration_digest: str
    method_id: str
    captured_at: str
    name: str
    value: float
    unit: str
    standard_uncertainty: float
    raw_payload_digest: str
    source_record_id: str
    previous_measurement_digest: str | None = None

    def validate(self) -> list[str]:
        errors: list[str] = []
        for name in (
            "measurement_id", "experiment_id", "sample_id", "instrument_id",
            "instrument_serial", "instrument_firmware", "calibration_id",
            "method_id", "name", "unit", "source_record_id",
        ):
            if not _text(getattr(self, name)):
                errors.append(f"{name} is required")
        for name in ("calibration_digest", "raw_payload_digest"):
            value = getattr(self, name)
            if not isinstance(value, str) or len(value) != 64 or any(
                char not in "0123456789abcdef" for char in value
            ):
                errors.append(f"{name} must be lowercase SHA-256")
        if self.previous_measurement_digest is not None:
            value = self.previous_measurement_digest
            if not isinstance(value, str) or len(value) != 64 or any(
                char not in "0123456789abcdef" for char in value
            ):
                errors.append("previous_measurement_digest must be lowercase SHA-256")
        if not _finite(self.value):
            errors.append("measurement value must be finite")
        if not _finite(self.standard_uncertainty) or self.standard_uncertainty < 0:
            errors.append("standard_uncertainty must be finite and non-negative")
        try:
            _utc(self.captured_at, "captured_at")
        except ValueError as exc:
            errors.append(str(exc))
        return errors

    @property
    def provenance_digest(self) -> str:
        errors = self.validate()
        if errors:
            raise ValueError("invalid measurement provenance: " + "; ".join(errors))
        return _digest({
            "schema": SCHEMA,
            "measurement": {
                "measurement_id": self.measurement_id,
                "experiment_id": self.experiment_id,
                "sample_id": self.sample_id,
                "instrument_id": self.instrument_id,
                "instrument_serial": self.instrument_serial,
                "instrument_firmware": self.instrument_firmware,
                "calibration_id": self.calibration_id,
                "calibration_digest": self.calibration_digest,
                "method_id": self.method_id,
                "captured_at": self.captured_at,
                "name": self.name,
                "value": self.value,
                "unit": self.unit,
                "standard_uncertainty": self.standard_uncertainty,
                "raw_payload_digest": self.raw_payload_digest,
                "source_record_id": self.source_record_id,
                "previous_measurement_digest": self.previous_measurement_digest,
            },
        })


def build_measurement_provenance(
    *,
    raw_payload: bytes,
    measurement_id: str,
    experiment_id: str,
    sample_id: str,
    instrument_id: str,
    instrument_serial: str,
    instrument_firmware: str,
    calibration_id: str,
    calibration_digest: str,
    method_id: str,
    captured_at: str,
    name: str,
    value: float,
    unit: str,
    standard_uncertainty: float,
    source_record_id: str,
    previous_measurement_digest: str | None = None,
) -> MeasurementProvenance:
    if not isinstance(raw_payload, bytes) or not raw_payload:
        raise ValueError("raw_payload must be non-empty bytes")
    record = MeasurementProvenance(
        measurement_id=measurement_id,
        experiment_id=experiment_id,
        sample_id=sample_id,
        instrument_id=instrument_id,
        instrument_serial=instrument_serial,
        instrument_firmware=instrument_firmware,
        calibration_id=calibration_id,
        calibration_digest=calibration_digest,
        method_id=method_id,
        captured_at=captured_at,
        name=name,
        value=value,
        unit=unit,
        standard_uncertainty=standard_uncertainty,
        raw_payload_digest=sha256(raw_payload).hexdigest(),
        source_record_id=source_record_id,
        previous_measurement_digest=previous_measurement_digest,
    )
    errors = record.validate()
    if errors:
        raise ValueError("invalid measurement provenance: " + "; ".join(errors))
    return record
