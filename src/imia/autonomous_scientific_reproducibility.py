"""Auditable records and bounded comparisons for independent scientific replication.

This module records supplied provenance; it does not authenticate laboratories,
instruments, raw data, calibration, or scientific truth.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from enum import Enum
import hashlib
import json
import math
from typing import Any


class ReplicationOutcome(str, Enum):
    CONSISTENT = "CONSISTENT_WITHIN_DECLARED_TOLERANCE"
    DIVERGENT = "DIVERGENT"
    INDETERMINATE = "INDETERMINATE"
    NOT_COMPARABLE = "NOT_COMPARABLE"


@dataclass(frozen=True)
class Measurement:
    value: float
    unit: str
    standard_uncertainty: float
    calibration_ref: str
    measurement_ref: str

    def __post_init__(self) -> None:
        if not math.isfinite(self.value):
            raise ValueError("measurement value must be finite")
        if not math.isfinite(self.standard_uncertainty) or self.standard_uncertainty < 0:
            raise ValueError("standard uncertainty must be finite and non-negative")
        if not self.unit.strip() or not self.calibration_ref.strip() or not self.measurement_ref.strip():
            raise ValueError("unit, calibration_ref, and measurement_ref are required")


@dataclass(frozen=True)
class ExperimentRecord:
    experiment_id: str
    protocol_digest: str
    outcome_schema: str
    laboratory_id: str
    operator_id: str
    instrument_id: str
    measurement: Measurement
    preregistered_at: str
    observed_at: str
    provenance_ref: str

    def __post_init__(self) -> None:
        required = (self.experiment_id, self.protocol_digest, self.outcome_schema,
                    self.laboratory_id, self.operator_id, self.instrument_id,
                    self.preregistered_at, self.observed_at, self.provenance_ref)
        if any(not value.strip() for value in required):
            raise ValueError("all experiment identity, protocol, time, and provenance fields are required")


@dataclass(frozen=True)
class ReplicationProtocol:
    protocol_id: str
    source_experiment_id: str
    frozen_protocol_digest: str
    max_normalized_difference: float
    preregistered_at: str

    def __post_init__(self) -> None:
        if not all((self.protocol_id, self.source_experiment_id,
                    self.frozen_protocol_digest, self.preregistered_at)):
            raise ValueError("replication protocol identifiers and preregistration are required")
        if not math.isfinite(self.max_normalized_difference) or self.max_normalized_difference < 0:
            raise ValueError("acceptance threshold must be finite and non-negative")


@dataclass(frozen=True)
class ReplicationAssessment:
    replication_id: str
    source_experiment_id: str
    outcome: ReplicationOutcome
    normalized_difference: float | None
    threshold: float
    rationale: str
    limitations: tuple[str, ...]


class ReproducibilityRegistry:
    """Append-only registry; all external evidence is treated as caller-supplied."""

    def __init__(self) -> None:
        self._experiments: dict[str, ExperimentRecord] = {}
        self._protocols: dict[str, ReplicationProtocol] = {}
        self._replications: dict[str, ExperimentRecord] = {}
        self._assessments: dict[str, ReplicationAssessment] = {}
        self._events: list[dict[str, Any]] = []

    @staticmethod
    def _digest(value: Any) -> str:
        payload = json.dumps(value, sort_keys=True, separators=(",", ":"), default=str)
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()

    def _append(self, event_type: str, payload: Any) -> None:
        previous = self._events[-1]["event_hash"] if self._events else "GENESIS"
        body = {"sequence": len(self._events) + 1, "previous_hash": previous,
                "event_type": event_type, "payload": asdict(payload) if hasattr(payload, "__dataclass_fields__") else payload}
        body["event_hash"] = self._digest(body)
        self._events.append(body)

    def register_source(self, record: ExperimentRecord) -> str:
        if record.experiment_id in self._experiments:
            raise ValueError("source experiment already registered")
        self._experiments[record.experiment_id] = record
        digest = self._digest(record)
        self._append("SOURCE_EXPERIMENT_REGISTERED", {"id": record.experiment_id, "digest": digest})
        return digest

    def preregister_replication(self, protocol: ReplicationProtocol) -> str:
        if protocol.protocol_id in self._protocols:
            raise ValueError("replication protocol already registered")
        source = self._experiments.get(protocol.source_experiment_id)
        if source is None:
            raise KeyError("source experiment is not registered")
        if protocol.frozen_protocol_digest != source.protocol_digest:
            raise ValueError("replication protocol digest must match the frozen source protocol")
        self._protocols[protocol.protocol_id] = protocol
        digest = self._digest(protocol)
        self._append("REPLICATION_PREREGISTERED", {"id": protocol.protocol_id, "digest": digest})
        return digest

    def register_replication(self, protocol_id: str, replication_id: str,
                             record: ExperimentRecord) -> ReplicationAssessment:
        if replication_id in self._replications:
            raise ValueError("replication already registered")
        protocol = self._protocols.get(protocol_id)
        if protocol is None:
            raise KeyError("replication protocol is not registered")
        source = self._experiments[protocol.source_experiment_id]
        if record.experiment_id != replication_id:
            raise ValueError("record experiment_id must equal replication_id")
        if record.protocol_digest != protocol.frozen_protocol_digest:
            raise ValueError("replication did not use the preregistered protocol digest")
        if record.outcome_schema != source.outcome_schema or record.measurement.unit != source.measurement.unit:
            outcome, delta, rationale = (ReplicationOutcome.NOT_COMPARABLE, None,
                "Outcome schema or measurement unit differs from the source.")
        elif (record.laboratory_id == source.laboratory_id or
              record.operator_id == source.operator_id or
              record.instrument_id == source.instrument_id):
            outcome, delta, rationale = (ReplicationOutcome.INDETERMINATE, None,
                "Independence requirement not met: laboratory, operator, and instrument must each differ.")
        else:
            a, b = source.measurement, record.measurement
            combined = math.hypot(a.standard_uncertainty, b.standard_uncertainty)
            if combined == 0:
                delta = 0.0 if a.value == b.value else math.inf
            else:
                delta = abs(a.value - b.value) / combined
            outcome = (ReplicationOutcome.CONSISTENT if delta <= protocol.max_normalized_difference
                       else ReplicationOutcome.DIVERGENT)
            rationale = ("Normalized difference is within the preregistered threshold."
                         if outcome == ReplicationOutcome.CONSISTENT
                         else "Normalized difference exceeds the preregistered threshold.")
        assessment = ReplicationAssessment(
            replication_id=replication_id, source_experiment_id=source.experiment_id,
            outcome=outcome, normalized_difference=delta,
            threshold=protocol.max_normalized_difference, rationale=rationale,
            limitations=("Provenance and calibration references are not independently authenticated.",
                         "This comparison is not a complete statistical reproducibility analysis.",
                         "No theory rejection, claim-status change, or evidence promotion occurs automatically."))
        self._replications[replication_id] = record
        self._assessments[replication_id] = assessment
        self._append("REPLICATION_ASSESSED", {"assessment": asdict(assessment),
                                               "record_digest": self._digest(record)})
        return assessment

    def get_assessment(self, replication_id: str) -> ReplicationAssessment:
        return self._assessments[replication_id]

    def audit_events(self) -> tuple[dict[str, Any], ...]:
        return tuple(dict(event) for event in self._events)

    def verify_audit_chain(self) -> bool:
        previous = "GENESIS"
        for expected_sequence, event in enumerate(self._events, start=1):
            body = {key: value for key, value in event.items() if key != "event_hash"}
            if body["sequence"] != expected_sequence or body["previous_hash"] != previous:
                return False
            if self._digest(body) != event["event_hash"]:
                return False
            previous = event["event_hash"]
        return True
