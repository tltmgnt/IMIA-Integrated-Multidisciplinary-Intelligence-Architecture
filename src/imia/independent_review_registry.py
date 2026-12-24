"""Authenticated independent-review attestations bound to campaign evidence.

The host supplies the signing key and reviewer authorization callback. This
in-memory registry does not itself provide reviewer identity, blind review,
independent compute infrastructure, or durable storage.
"""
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

SCHEMA = "imia.independent-review-attestation.v1"


def _canonical(value: Any) -> bytes:
    return json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
        allow_nan=False,
    ).encode("utf-8")


def _digest(value: Any) -> str:
    return hashlib.sha256(_canonical(value)).hexdigest()


@dataclass(frozen=True)
class IndependentReviewAttestation:
    attestation_id: str
    run_id: str
    problem_id: str
    reviewer_id: str
    operator_id: str
    review_environment_id: str
    primary_environment_id: str
    review_implementation_id: str
    primary_implementation_id: str
    output_digest: str
    reproduction_digest: str
    review_scope: str
    disposition: str
    findings_digest: str
    artifact_digest: str
    issued_at: float
    signature: str

    def signed_payload(self) -> dict[str, Any]:
        payload = asdict(self)
        payload.pop("signature")
        payload["schema"] = SCHEMA
        return payload


class IndependentReviewRegistry:
    """In-memory signed ledger; reviewer identity is delegated to the host."""

    def __init__(
        self,
        *,
        signing_key: bytes,
        authorize_reviewer: Callable[[str, str], bool],
        clock: Callable[[], float] = time.time,
    ) -> None:
        if not isinstance(signing_key, bytes) or len(signing_key) < 32:
            raise ValueError("signing_key must contain at least 32 bytes")
        if not callable(authorize_reviewer) or not callable(clock):
            raise TypeError("authorization and clock must be callable")
        self._key = signing_key
        self._authorize = authorize_reviewer
        self._clock = clock
        self._lock = RLock()
        self._records: dict[str, IndependentReviewAttestation] = {}
        self._events: list[dict[str, Any]] = []

    def issue(
        self,
        *,
        run_id: str,
        problem_id: str,
        reviewer_id: str,
        operator_id: str,
        review_environment_id: str,
        primary_environment_id: str,
        review_implementation_id: str,
        primary_implementation_id: str,
        output_digest: str,
        reproduction_digest: str,
        review_scope: str,
        disposition: str,
        findings: Any,
        artifact: Any,
        issued_at: float | None = None,
    ) -> dict[str, Any]:
        text_fields = {
            "run_id": run_id, "problem_id": problem_id,
            "reviewer_id": reviewer_id, "operator_id": operator_id,
            "review_environment_id": review_environment_id,
            "primary_environment_id": primary_environment_id,
            "review_implementation_id": review_implementation_id,
            "primary_implementation_id": primary_implementation_id,
            "review_scope": review_scope, "disposition": disposition,
        }
        if any(not isinstance(value, str) or not value.strip()
               for value in text_fields.values()):
            raise ValueError("all review identity, scope and disposition fields are required")
        if reviewer_id == operator_id:
            raise ValueError("independent reviewer must differ from campaign operator")
        if review_environment_id == primary_environment_id:
            raise ValueError("review environment must differ from primary execution environment")
        if review_implementation_id == primary_implementation_id:
            raise ValueError("review implementation must differ from primary implementation")
        for name, value in (("output_digest", output_digest),
                            ("reproduction_digest", reproduction_digest)):
            if (not isinstance(value, str) or len(value) != 64
                    or any(char not in "0123456789abcdef" for char in value)):
                raise ValueError(f"{name} must be a lowercase SHA-256 digest")
        if not isinstance(findings, (dict, list, str)):
            raise TypeError("findings must be JSON-compatible structured review content")
        if not isinstance(artifact, dict) or not artifact:
            raise ValueError("review artifact must be a non-empty JSON object")
        findings_digest = _digest(findings)
        artifact_digest = _digest(artifact)
        issued = self._clock() if issued_at is None else issued_at
        if (isinstance(issued, bool) or not isinstance(issued, (int, float))
                or not math.isfinite(issued)):
            raise ValueError("issued_at must be finite")
        try:
            authorized = self._authorize(reviewer_id, run_id)
        except Exception as exc:
            raise PermissionError("reviewer authorization check failed") from exc
        if authorized is not True:
            raise PermissionError("reviewer is not authorized for this campaign")
        attestation_id = secrets.token_urlsafe(24)
        unsigned = {
            "schema": SCHEMA, "attestation_id": attestation_id,
            "run_id": run_id, "problem_id": problem_id,
            "reviewer_id": reviewer_id, "operator_id": operator_id,
            "review_environment_id": review_environment_id,
            "primary_environment_id": primary_environment_id,
            "review_implementation_id": review_implementation_id,
            "primary_implementation_id": primary_implementation_id,
            "output_digest": output_digest,
            "reproduction_digest": reproduction_digest,
            "review_scope": review_scope, "disposition": disposition,
            "findings_digest": findings_digest, "artifact_digest": artifact_digest,
            "issued_at": float(issued),
        }
        signature = hmac.new(self._key, _canonical(unsigned), hashlib.sha256).hexdigest()
        record = IndependentReviewAttestation(
            attestation_id=attestation_id, run_id=run_id, problem_id=problem_id,
            reviewer_id=reviewer_id, operator_id=operator_id,
            review_environment_id=review_environment_id,
            primary_environment_id=primary_environment_id,
            review_implementation_id=review_implementation_id,
            primary_implementation_id=primary_implementation_id,
            output_digest=output_digest, reproduction_digest=reproduction_digest,
            review_scope=review_scope, disposition=disposition,
            findings_digest=findings_digest, artifact_digest=artifact_digest,
            issued_at=float(issued), signature=signature,
        )
        with self._lock:
            self._records[attestation_id] = record
            self._append_event("INDEPENDENT_REVIEW_ATTESTED", {
                "attestation_id": attestation_id, "run_id": run_id,
                "reviewer_id": reviewer_id, "artifact_digest": artifact_digest,
            })
        return self.snapshot_record(attestation_id)

    def verify(
        self,
        attestation_id: str,
        *,
        run_id: str,
        problem_id: str,
        operator_id: str,
        primary_environment_id: str,
        primary_implementation_id: str,
        output_digest: str,
        reproduction_digest: str,
        artifact: Any,
    ) -> dict[str, Any]:
        with self._lock:
            record = self._records.get(attestation_id)
            if record is None:
                return {"valid": False, "decision": "ATTESTATION_NOT_FOUND"}
            expected_signature = hmac.new(
                self._key, _canonical(record.signed_payload()), hashlib.sha256,
            ).hexdigest()
            if not hmac.compare_digest(expected_signature, record.signature):
                return {"valid": False, "decision": "ATTESTATION_SIGNATURE_INVALID"}
            try:
                supplied_artifact_digest = _digest(artifact)
            except (TypeError, ValueError):
                return {"valid": False, "decision": "ATTESTATION_ARTIFACT_INVALID"}
            comparisons = {
                "run_id": (record.run_id, run_id),
                "problem_id": (record.problem_id, problem_id),
                "operator_id": (record.operator_id, operator_id),
                "primary_environment_id": (record.primary_environment_id, primary_environment_id),
                "primary_implementation_id": (record.primary_implementation_id, primary_implementation_id),
                "output_digest": (record.output_digest, output_digest),
                "reproduction_digest": (record.reproduction_digest, reproduction_digest),
                "artifact_digest": (record.artifact_digest, supplied_artifact_digest),
            }
            mismatches = [name for name, (actual, expected) in comparisons.items()
                          if not hmac.compare_digest(str(actual), str(expected))]
            if mismatches:
                return {"valid": False, "decision": "ATTESTATION_BINDING_MISMATCH",
                        "mismatched_fields": mismatches}
            if record.reviewer_id == record.operator_id:
                return {"valid": False, "decision": "REVIEWER_NOT_INDEPENDENT"}
            if record.review_environment_id == record.primary_environment_id:
                return {"valid": False, "decision": "REVIEW_ENVIRONMENT_NOT_INDEPENDENT"}
            if record.review_implementation_id == record.primary_implementation_id:
                return {"valid": False, "decision": "REVIEW_IMPLEMENTATION_NOT_INDEPENDENT"}
            return {
                "valid": True, "decision": "ATTESTATION_VERIFIED",
                "attestation_id": attestation_id, "reviewer_id": record.reviewer_id,
                "review_environment_id": record.review_environment_id,
                "review_implementation_id": record.review_implementation_id,
                "review_scope": record.review_scope, "disposition": record.disposition,
                "findings_digest": record.findings_digest,
                "artifact_digest": record.artifact_digest,
            }


    @classmethod
    def from_snapshot(
        cls, snapshot: Any, *, signing_key: bytes,
    ) -> IndependentReviewRegistry:
        """Restore a verified registry snapshot without enabling new issuance."""
        if not isinstance(snapshot, dict) or snapshot.get("schema") != SCHEMA:
            raise ValueError("independent-review registry snapshot schema is invalid")
        records = snapshot.get("records")
        events = snapshot.get("events")
        if not isinstance(records, list) or not isinstance(events, list):
            raise TypeError("registry snapshot records and events must be lists")
        registry = cls(
            signing_key=signing_key,
            authorize_reviewer=lambda _reviewer_id, _run_id: False,
        )
        for raw in records:
            if not isinstance(raw, dict):
                raise TypeError("registry snapshot record must be an object")
            try:
                record = IndependentReviewAttestation(**raw)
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
            or any(event.get("event_type") != "INDEPENDENT_REVIEW_ATTESTED" for event in registry._events)
        ):
            raise ValueError("registry snapshot events do not match attestation records")
        return registry

    def snapshot_record(self, attestation_id: str) -> dict[str, Any]:
        with self._lock:
            record = self._records[attestation_id]
            return asdict(record)

    def snapshot(self) -> dict[str, Any]:
        with self._lock:
            return {
                "schema": SCHEMA,
                "records": [asdict(self._records[key]) for key in sorted(self._records)],
                "events": json.loads(_canonical(self._events)),
                "audit_valid": self.audit_is_valid(),
            }

    def audit_is_valid(self) -> bool:
        with self._lock:
            previous = "0" * 64
            for index, event in enumerate(self._events):
                payload = {key: value for key, value in event.items()
                           if key != "event_digest"}
                if event.get("sequence") != index or event.get("previous_digest") != previous:
                    return False
                if event.get("event_digest") != _digest(payload):
                    return False
                previous = event["event_digest"]
            return True

    def _append_event(self, event_type: str, payload: dict[str, Any]) -> None:
        event = {
            "sequence": len(self._events), "event_type": event_type,
            "payload": json.loads(_canonical(payload)),
            "previous_digest": self._events[-1]["event_digest"] if self._events else "0" * 64,
        }
        event["event_digest"] = _digest(event)
        self._events.append(event)
