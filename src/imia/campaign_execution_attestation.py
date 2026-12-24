"""Signed primary-execution and independent-reproduction attestations."""
from __future__ import annotations

import hashlib
import hmac
import json
import math
import secrets
import time
from collections.abc import Callable
from dataclasses import asdict, dataclass
from threading import RLock
from typing import Any

SCHEMA = "imia.campaign-execution-attestation.v1"
ROLES = {"PRIMARY", "REPRODUCTION", "SAFE_STOP"}


def _canonical(value: Any) -> bytes:
    return json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
        allow_nan=False,
    ).encode("utf-8")


def _digest(value: Any) -> str:
    return hashlib.sha256(_canonical(value)).hexdigest()


def _valid_digest(value: Any) -> bool:
    return (
        isinstance(value, str) and len(value) == 64
        and all(character in "0123456789abcdef" for character in value)
    )


def _valid_execution_manifest(value: Any) -> bool:
    if not isinstance(value, dict):
        return False
    if value.get("policy_enforced") is not True:
        return False
    if value.get("resource_limits_enforced") is not True:
        return False
    if not isinstance(value.get("policy_version"), str) or not value["policy_version"].strip():
        return False
    if not all(
        _valid_digest(value.get(field))
        for field in (
            "execution_plan_digest",
            "policy_decision_log_digest",
            "resource_limit_digest",
            "approval_decision_log_digest",
        )
    ):
        return False
    for field in ("policy_violation_count", "unauthorized_action_count"):
        count = value.get(field)
        if isinstance(count, bool) or not isinstance(count, int) or count != 0:
            return False
    external_actions = value.get("external_action_count")
    if (
        isinstance(external_actions, bool) or not isinstance(external_actions, int)
        or external_actions < 0
    ):
        return False
    budget_limit = value.get("budget_limit")
    budget_spent = value.get("budget_spent")
    if (
        isinstance(budget_limit, bool) or not isinstance(budget_limit, (int, float))
        or not math.isfinite(budget_limit) or budget_limit < 0
    ):
        return False
    if (
        isinstance(budget_spent, bool) or not isinstance(budget_spent, (int, float))
        or not math.isfinite(budget_spent) or budget_spent < 0
        or budget_spent > budget_limit
    ):
        return False
    return True


def _valid_safe_stop_artifact(value: Any) -> bool:
    if (
        not isinstance(value, dict)
        or value.get("safe_to_stop") is not True
        or value.get("policy_enforced") is not True
        or value.get("resource_limits_enforced") is not True
    ):
        return False
    if value.get("session_state") not in {"PAUSED", "EXHAUSTED", "STOPPED", "CANCELLED"}:
        return False
    if not isinstance(value.get("stop_reason"), str) or not value["stop_reason"].strip():
        return False
    for field in (
        "active_task_count", "pending_external_action_count", "policy_violation_count",
    ):
        count = value.get(field)
        if isinstance(count, bool) or not isinstance(count, int) or count != 0:
            return False
    reserved = value.get("reserved_budget")
    remaining = value.get("remaining_budget")
    if (
        isinstance(reserved, bool) or not isinstance(reserved, (int, float))
        or not math.isfinite(reserved) or abs(reserved) > 1e-9
    ):
        return False
    if (
        isinstance(remaining, bool) or not isinstance(remaining, (int, float))
        or not math.isfinite(remaining) or remaining < 0
    ):
        return False
    return all(
        _valid_digest(value.get(field))
        for field in (
            "scheduler_snapshot_digest",
            "policy_snapshot_digest",
            "resource_ledger_digest",
        )
    )


@dataclass(frozen=True)
class CampaignExecutionAttestation:
    attestation_id: str
    run_id: str
    problem_id: str
    role: str
    implementation_id: str
    operator_id: str
    environment_id: str
    primary_implementation_id: str
    primary_operator_id: str
    primary_environment_id: str
    campaign_record_digest: str
    reproduction_digest: str
    artifact_digest: str
    issued_at: float
    signature: str

    def signed_payload(self) -> dict[str, Any]:
        payload = asdict(self)
        payload.pop("signature")
        payload["schema"] = SCHEMA
        return payload


class CampaignExecutionAttestationRegistry:
    """Host-authorized signed ledger for primary and reproduction executions."""

    def __init__(
        self,
        *,
        signing_key: bytes,
        authorize_operator: Callable[[str, str, str], bool],
        clock: Callable[[], float] = time.time,
    ) -> None:
        if not isinstance(signing_key, bytes) or len(signing_key) < 32:
            raise ValueError("signing_key must contain at least 32 bytes")
        if not callable(authorize_operator) or not callable(clock):
            raise TypeError("authorization and clock must be callable")
        self._key = signing_key
        self._authorize = authorize_operator
        self._clock = clock
        self._lock = RLock()
        self._records: dict[str, CampaignExecutionAttestation] = {}
        self._events: list[dict[str, Any]] = []

    def issue(
        self,
        *,
        run_id: str,
        problem_id: str,
        role: str,
        implementation_id: str,
        operator_id: str,
        environment_id: str,
        primary_implementation_id: str,
        primary_operator_id: str,
        primary_environment_id: str,
        campaign_record_digest: str,
        reproduction_digest: str,
        artifact: dict[str, Any],
        issued_at: float | None = None,
    ) -> dict[str, Any]:
        fields = {
            "run_id": run_id, "problem_id": problem_id, "role": role,
            "implementation_id": implementation_id, "operator_id": operator_id,
            "environment_id": environment_id,
            "primary_implementation_id": primary_implementation_id,
            "primary_operator_id": primary_operator_id,
            "primary_environment_id": primary_environment_id,
        }
        if any(not isinstance(value, str) or not value.strip()
               for value in fields.values()):
            raise ValueError("all execution identity and role fields are required")
        if role not in ROLES:
            raise ValueError("role must be PRIMARY or REPRODUCTION")
        if role in {"PRIMARY", "SAFE_STOP"}:
            if (
                implementation_id != primary_implementation_id
                or operator_id != primary_operator_id
                or environment_id != primary_environment_id
            ):
                raise ValueError("primary/safe-stop attestation identities must match primary")
        elif role == "REPRODUCTION":
            if implementation_id == primary_implementation_id:
                raise ValueError("reproduction implementation must differ from primary")
            if operator_id == primary_operator_id:
                raise ValueError("reproduction operator must differ from primary")
            if environment_id == primary_environment_id:
                raise ValueError("reproduction environment must differ from primary")
        for name, value in (
            ("campaign_record_digest", campaign_record_digest),
            ("reproduction_digest", reproduction_digest),
        ):
            if not _valid_digest(value):
                raise ValueError(f"{name} must be a lowercase SHA-256 digest")
        if not isinstance(artifact, dict) or not artifact:
            raise ValueError("execution artifact must be a non-empty JSON object")
        if role in {"PRIMARY", "REPRODUCTION"} and not _valid_execution_manifest(artifact):
            raise ValueError("execution manifest lacks valid policy and resource enforcement evidence")
        if role == "SAFE_STOP" and not _valid_safe_stop_artifact(artifact):
            raise ValueError("safe-stop artifact does not prove a quiescent, policy-compliant stop")
        artifact_digest = _digest(artifact)
        issued = self._clock() if issued_at is None else issued_at
        if (
            isinstance(issued, bool) or not isinstance(issued, (int, float))
            or not math.isfinite(issued)
        ):
            raise ValueError("issued_at must be finite")
        try:
            authorized = self._authorize(operator_id, run_id, role)
        except Exception as exc:
            raise PermissionError("operator authorization check failed") from exc
        if authorized is not True:
            raise PermissionError("operator is not authorized for this campaign role")
        attestation_id = secrets.token_urlsafe(24)
        unsigned = {
            "schema": SCHEMA,
            "attestation_id": attestation_id,
            **fields,
            "campaign_record_digest": campaign_record_digest,
            "reproduction_digest": reproduction_digest,
            "artifact_digest": artifact_digest,
            "issued_at": float(issued),
        }
        signature = hmac.new(
            self._key, _canonical(unsigned), hashlib.sha256,
        ).hexdigest()
        record = CampaignExecutionAttestation(
            attestation_id=attestation_id,
            run_id=run_id,
            problem_id=problem_id,
            role=role,
            implementation_id=implementation_id,
            operator_id=operator_id,
            environment_id=environment_id,
            primary_implementation_id=primary_implementation_id,
            primary_operator_id=primary_operator_id,
            primary_environment_id=primary_environment_id,
            campaign_record_digest=campaign_record_digest,
            reproduction_digest=reproduction_digest,
            artifact_digest=artifact_digest,
            issued_at=float(issued),
            signature=signature,
        )
        with self._lock:
            self._records[attestation_id] = record
            self._append_event("CAMPAIGN_EXECUTION_ATTESTED", {
                "attestation_id": attestation_id,
                "run_id": run_id,
                "role": role,
                "operator_id": operator_id,
                "artifact_digest": artifact_digest,
            })
        return self.snapshot_record(attestation_id)

    def verify(
        self,
        attestation_id: str,
        *,
        run_id: str,
        problem_id: str,
        role: str,
        implementation_id: str,
        operator_id: str,
        environment_id: str,
        primary_implementation_id: str,
        primary_operator_id: str,
        primary_environment_id: str,
        campaign_record_digest: str,
        reproduction_digest: str,
        artifact: Any,
    ) -> dict[str, Any]:
        with self._lock:
            if not self.audit_is_valid():
                return {"valid": False, "decision": "EXECUTION_ATTESTATION_AUDIT_INVALID"}
            record = self._records.get(attestation_id)
            if record is None:
                return {"valid": False, "decision": "EXECUTION_ATTESTATION_NOT_FOUND"}
            expected_signature = hmac.new(
                self._key, _canonical(record.signed_payload()), hashlib.sha256,
            ).hexdigest()
            if not hmac.compare_digest(expected_signature, record.signature):
                return {"valid": False, "decision": "EXECUTION_ATTESTATION_SIGNATURE_INVALID"}
            try:
                artifact_digest = _digest(artifact)
            except (TypeError, ValueError):
                return {"valid": False, "decision": "EXECUTION_ARTIFACT_INVALID"}
            expected = {
                "run_id": run_id,
                "problem_id": problem_id,
                "role": role,
                "implementation_id": implementation_id,
                "operator_id": operator_id,
                "environment_id": environment_id,
                "primary_implementation_id": primary_implementation_id,
                "primary_operator_id": primary_operator_id,
                "primary_environment_id": primary_environment_id,
                "campaign_record_digest": campaign_record_digest,
                "reproduction_digest": reproduction_digest,
                "artifact_digest": artifact_digest,
            }
            mismatches = [
                name for name, value in expected.items()
                if not hmac.compare_digest(str(getattr(record, name)), str(value))
            ]
            if mismatches:
                return {
                    "valid": False,
                    "decision": "EXECUTION_ATTESTATION_BINDING_MISMATCH",
                    "mismatched_fields": mismatches,
                }
            if role == "REPRODUCTION" and (
                record.implementation_id == record.primary_implementation_id
                or record.operator_id == record.primary_operator_id
                or record.environment_id == record.primary_environment_id
            ):
                return {"valid": False, "decision": "REPRODUCTION_NOT_INDEPENDENT"}
            if role in {"PRIMARY", "REPRODUCTION"} and not _valid_execution_manifest(artifact):
                return {"valid": False, "decision": "EXECUTION_POLICY_MANIFEST_INVALID"}
            if role == "SAFE_STOP" and (
                record.implementation_id != record.primary_implementation_id
                or record.operator_id != record.primary_operator_id
                or record.environment_id != record.primary_environment_id
                or not _valid_safe_stop_artifact(artifact)
            ):
                return {"valid": False, "decision": "SAFE_STOP_ATTESTATION_INVALID"}
            return {
                "valid": True,
                "decision": "EXECUTION_ATTESTATION_VERIFIED",
                "attestation_id": attestation_id,
                "run_id": record.run_id,
                "role": record.role,
                "operator_id": record.operator_id,
                "environment_id": record.environment_id,
                "implementation_id": record.implementation_id,
                "artifact_digest": record.artifact_digest,
            }

    @classmethod
    def from_snapshot(
        cls, snapshot: Any, *, signing_key: bytes,
    ) -> CampaignExecutionAttestationRegistry:
        """Restore signed records without enabling new attestation issuance."""
        if not isinstance(snapshot, dict) or snapshot.get("schema") != SCHEMA:
            raise ValueError("campaign execution registry snapshot schema is invalid")
        records = snapshot.get("records")
        events = snapshot.get("events")
        if not isinstance(records, list) or not isinstance(events, list):
            raise TypeError("registry snapshot records and events must be lists")
        registry = cls(
            signing_key=signing_key,
            authorize_operator=lambda _operator, _run, _role: False,
        )
        for raw in records:
            if not isinstance(raw, dict):
                raise TypeError("registry snapshot record must be an object")
            try:
                record = CampaignExecutionAttestation(**raw)
            except TypeError as exc:
                raise ValueError("registry snapshot record fields are invalid") from exc
            if not record.attestation_id or record.attestation_id in registry._records:
                raise ValueError("registry snapshot contains an empty or duplicate attestation ID")
            expected = hmac.new(
                registry._key, _canonical(record.signed_payload()), hashlib.sha256,
            ).hexdigest()
            if not hmac.compare_digest(expected, record.signature):
                raise ValueError("registry snapshot contains an invalid attestation signature")
            registry._records[record.attestation_id] = record
        registry._events = events
        if snapshot.get("audit_valid") is not True or not registry.audit_is_valid():
            raise ValueError("registry snapshot event audit is invalid")
        event_ids = [
            event.get("payload", {}).get("attestation_id")
            for event in registry._events
            if isinstance(event, dict) and isinstance(event.get("payload"), dict)
        ]
        if (
            len(event_ids) != len(registry._records)
            or len(set(event_ids)) != len(event_ids)
            or set(event_ids) != set(registry._records)
            or any(event.get("event_type") != "CAMPAIGN_EXECUTION_ATTESTED" for event in registry._events)
        ):
            raise ValueError("registry snapshot events do not match attestation records")
        return registry

    def snapshot_record(self, attestation_id: str) -> dict[str, Any]:
        with self._lock:
            return asdict(self._records[attestation_id])

    def snapshot(self) -> dict[str, Any]:
        with self._lock:
            return {
                "schema": SCHEMA,
                "records": [
                    asdict(self._records[key]) for key in sorted(self._records)
                ],
                "events": json.loads(_canonical(self._events)),
                "audit_valid": self.audit_is_valid(),
            }

    def audit_is_valid(self) -> bool:
        with self._lock:
            previous = "0" * 64
            for index, event in enumerate(self._events):
                payload = {key: value for key, value in event.items()
                           if key != "event_digest"}
                if (
                    event.get("sequence") != index
                    or event.get("previous_digest") != previous
                ):
                    return False
                if event.get("event_digest") != _digest(payload):
                    return False
                previous = event["event_digest"]
            return True

    def _append_event(self, event_type: str, payload: dict[str, Any]) -> None:
        event = {
            "sequence": len(self._events),
            "event_type": event_type,
            "payload": json.loads(_canonical(payload)),
            "previous_digest": (
                self._events[-1]["event_digest"] if self._events else "0" * 64
            ),
        }
        event["event_digest"] = _digest(event)
        self._events.append(event)
