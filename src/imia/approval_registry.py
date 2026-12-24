from __future__ import annotations

import hashlib
import hmac
import json
import math
import secrets
import time
from collections.abc import Callable, Mapping
from dataclasses import asdict, dataclass
from functools import wraps
from threading import RLock
from typing import Any

SCHEMA = "imia.operational-approval.v1"


def _canonical(value: Any) -> bytes:
    return json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
        allow_nan=False,
    ).encode("utf-8")


def _digest(value: Any) -> str:
    return hashlib.sha256(_canonical(value)).hexdigest()


def approval_request_digest(envelope: Mapping[str, Any]) -> str:
    if not isinstance(envelope, Mapping):
        raise TypeError("approval envelope must be a mapping")
    return _digest(dict(envelope))


def _synchronized(method):
    @wraps(method)
    def wrapped(self, *args, **kwargs):
        with self._lock:
            return method(self, *args, **kwargs)
    return wrapped


@dataclass(frozen=True)
class ApprovalRecord:
    approval_id: str
    request_digest: str
    approver_id: str
    reason: str
    issued_at: float
    expires_at: float
    signature: str

    def signed_payload(self) -> dict[str, Any]:
        return {
            "schema": SCHEMA,
            "approval_id": self.approval_id,
            "request_digest": self.request_digest,
            "approver_id": self.approver_id,
            "reason": self.reason,
            "issued_at": self.issued_at,
            "expires_at": self.expires_at,
        }


class ApprovalRegistry:
    """In-memory HMAC approval ledger with host-verified approver identities."""

    def __init__(
        self,
        *,
        signing_key: bytes,
        authorize_approver: Callable[[str, str], bool],
        clock: Callable[[], float] = time.time,
    ) -> None:
        if not isinstance(signing_key, bytes) or len(signing_key) < 32:
            raise ValueError("signing_key must contain at least 32 bytes")
        if not callable(authorize_approver):
            raise TypeError("authorize_approver must be callable")
        if not callable(clock):
            raise TypeError("clock must be callable")
        self._lock = RLock()
        self._signing_key = signing_key
        self._authorize_approver = authorize_approver
        self._clock = clock
        self._records: dict[str, ApprovalRecord] = {}
        self._status: dict[str, str] = {}
        self._consumed_at: dict[str, float] = {}
        self.events: list[dict[str, Any]] = []

    @_synchronized
    def issue(
        self,
        *,
        request_digest: str,
        approver_id: str,
        reason: str,
        expires_at: float,
        issued_at: float | None = None,
    ) -> dict[str, Any]:
        if (not isinstance(request_digest, str) or len(request_digest) != 64
                or any(ch not in "0123456789abcdef" for ch in request_digest)):
            raise ValueError("request_digest must be a lowercase SHA-256 hex digest")
        if not isinstance(approver_id, str) or not approver_id.strip():
            raise ValueError("approver_id must be non-empty")
        if not isinstance(reason, str) or not reason.strip():
            raise ValueError("reason must be non-empty")
        issued = self._clock() if issued_at is None else issued_at
        if (isinstance(issued, bool) or not isinstance(issued, (int, float))
                or not math.isfinite(issued)):
            raise ValueError("issued_at must be finite")
        if (isinstance(expires_at, bool) or not isinstance(expires_at, (int, float))
                or not math.isfinite(expires_at) or expires_at <= issued):
            raise ValueError("expires_at must be finite and later than issued_at")
        try:
            authorized = self._authorize_approver(approver_id, request_digest)
        except Exception as exc:
            raise PermissionError("approver authorization check failed") from exc
        if authorized is not True:
            raise PermissionError("approver is not authorized to issue approvals")
        approval_id = secrets.token_urlsafe(24)
        unsigned = {
            "schema": SCHEMA, "approval_id": approval_id,
            "request_digest": request_digest, "approver_id": approver_id,
            "reason": reason, "issued_at": float(issued),
            "expires_at": float(expires_at),
        }
        signature = hmac.new(self._signing_key, _canonical(unsigned), hashlib.sha256).hexdigest()
        record = ApprovalRecord(
            approval_id=approval_id, request_digest=request_digest,
            approver_id=approver_id, reason=reason, issued_at=float(issued),
            expires_at=float(expires_at), signature=signature,
        )
        self._records[approval_id] = record
        self._status[approval_id] = "ISSUED"
        self._record("APPROVAL_ISSUED", {
            "approval_id": approval_id, "request_digest": request_digest,
            "approver_id": approver_id, "reason_digest": _digest(reason),
            "issued_at": float(issued), "expires_at": float(expires_at),
        })
        return self.record_snapshot(approval_id)

    @_synchronized
    def consume(
        self,
        approval_id: str,
        *,
        request_digest: str,
        consumer_id: str = "orchestrator",
        now: float | None = None,
    ) -> dict[str, Any]:
        if not isinstance(approval_id, str) or not approval_id:
            return {"allowed": False, "decision": "APPROVAL_NOT_FOUND"}
        record = self._records.get(approval_id)
        if record is None:
            return {"allowed": False, "decision": "APPROVAL_NOT_FOUND"}
        if not isinstance(consumer_id, str) or not consumer_id.strip():
            raise ValueError("consumer_id must be non-empty")
        expected = hmac.new(
            self._signing_key, _canonical(record.signed_payload()), hashlib.sha256,
        ).hexdigest()
        if not hmac.compare_digest(expected, record.signature):
            return {"allowed": False, "decision": "APPROVAL_SIGNATURE_INVALID"}
        if not isinstance(request_digest, str) or not hmac.compare_digest(
            record.request_digest, request_digest,
        ):
            return {"allowed": False, "decision": "APPROVAL_REQUEST_MISMATCH"}
        state = self._status.get(approval_id)
        if state != "ISSUED":
            return {
                "allowed": False,
                "decision": "APPROVAL_ALREADY_CONSUMED" if state == "CONSUMED"
                            else "APPROVAL_REVOKED" if state == "REVOKED"
                            else "APPROVAL_EXPIRED" if state == "EXPIRED"
                            else "APPROVAL_NOT_ACTIVE",
            }
        current = self._clock() if now is None else now
        if (isinstance(current, bool) or not isinstance(current, (int, float))
                or not math.isfinite(current)):
            raise ValueError("now must be finite")
        if current < record.issued_at:
            return {"allowed": False, "decision": "APPROVAL_NOT_YET_VALID"}
        if current >= record.expires_at:
            self._status[approval_id] = "EXPIRED"
            self._record("APPROVAL_EXPIRED", {
                "approval_id": approval_id, "observed_at": float(current),
            })
            return {"allowed": False, "decision": "APPROVAL_EXPIRED"}
        self._status[approval_id] = "CONSUMED"
        self._consumed_at[approval_id] = float(current)
        self._record("APPROVAL_CONSUMED", {
            "approval_id": approval_id, "consumer_id": consumer_id,
            "consumed_at": float(current), "request_digest": request_digest,
        })
        return {
            "allowed": True, "decision": "APPROVAL_CONSUMED",
            "approval_id": approval_id, "approver_id": record.approver_id,
            "consumed_at": float(current),
        }

    @_synchronized
    def revoke(
        self,
        approval_id: str,
        *,
        revoked_by: str,
        reason: str,
        now: float | None = None,
    ) -> dict[str, Any]:
        if not isinstance(approval_id, str) or not approval_id:
            raise KeyError("unknown approval record")
        record = self._records.get(approval_id)
        if record is None:
            raise KeyError("unknown approval record")
        if not isinstance(revoked_by, str) or not revoked_by.strip():
            raise ValueError("revoked_by must be non-empty")
        if not isinstance(reason, str) or not reason.strip():
            raise ValueError("reason must be non-empty")
        try:
            authorized = self._authorize_approver(revoked_by, record.request_digest)
        except Exception as exc:
            raise PermissionError("revoker authorization check failed") from exc
        if authorized is not True:
            raise PermissionError("revoker is not authorized")
        if self._status.get(approval_id) != "ISSUED":
            raise ValueError("only an active, unused approval can be revoked")
        current = self._clock() if now is None else now
        if (isinstance(current, bool) or not isinstance(current, (int, float))
                or not math.isfinite(current)):
            raise ValueError("now must be finite")
        self._status[approval_id] = "REVOKED"
        self._record("APPROVAL_REVOKED", {
            "approval_id": approval_id, "revoked_by": revoked_by,
            "reason_digest": _digest(reason), "revoked_at": float(current),
        })
        return self.record_snapshot(approval_id)

    @_synchronized
    def record_snapshot(self, approval_id: str) -> dict[str, Any]:
        if not isinstance(approval_id, str) or not approval_id:
            raise KeyError("unknown approval record")
        record = self._records[approval_id]
        return {
            **asdict(record),
            "status": self._status.get(approval_id, "UNKNOWN"),
            "consumed_at": self._consumed_at.get(approval_id),
        }

    @classmethod
    def from_snapshot(
        cls,
        snapshot: Any,
        *,
        signing_key: bytes,
        authorize_approver: Callable[[str, str], bool],
        clock: Callable[[], float] = time.time,
    ) -> ApprovalRegistry:
        """Restore signed approvals and their consumed/revoked/expired lifecycle without reissuing."""
        if not isinstance(snapshot, dict):
            raise TypeError("approval registry snapshot must be an object")
        if snapshot.get("schema") != SCHEMA:
            raise ValueError("approval registry snapshot schema is invalid")
        records = snapshot.get("records")
        events = snapshot.get("events")
        if not isinstance(records, list) or not isinstance(events, list):
            raise TypeError("approval registry snapshot records and events must be lists")
        registry = cls(
            signing_key=signing_key,
            authorize_approver=authorize_approver,
            clock=clock,
        )
        for raw in records:
            if not isinstance(raw, dict):
                raise TypeError("approval registry snapshot record must be an object")
            try:
                record = ApprovalRecord(
                    approval_id=raw["approval_id"],
                    request_digest=raw["request_digest"],
                    approver_id=raw["approver_id"],
                    reason=raw["reason"],
                    issued_at=raw["issued_at"],
                    expires_at=raw["expires_at"],
                    signature=raw["signature"],
                )
                status = raw["status"]
                consumed_at = raw.get("consumed_at")
            except (KeyError, TypeError) as exc:
                raise ValueError("approval registry snapshot record fields are invalid") from exc
            if (
                not isinstance(record.approval_id, str) or not record.approval_id
                or not isinstance(record.request_digest, str) or len(record.request_digest) != 64
                or any(char not in "0123456789abcdef" for char in record.request_digest)
                or not isinstance(record.approver_id, str) or not record.approver_id
                or not isinstance(record.reason, str) or not record.reason
                or isinstance(record.issued_at, bool) or not isinstance(record.issued_at, (int, float))
                or not math.isfinite(record.issued_at)
                or isinstance(record.expires_at, bool) or not isinstance(record.expires_at, (int, float))
                or not math.isfinite(record.expires_at) or record.expires_at <= record.issued_at
                or not isinstance(record.signature, str) or len(record.signature) != 64
                or status not in {"ISSUED", "CONSUMED", "REVOKED", "EXPIRED"}
            ):
                raise ValueError("approval registry snapshot record is invalid")
            expected_signature = hmac.new(
                signing_key, _canonical(record.signed_payload()), hashlib.sha256,
            ).hexdigest()
            if not hmac.compare_digest(expected_signature, record.signature):
                raise ValueError("approval registry snapshot contains an invalid HMAC signature")
            if status == "CONSUMED":
                if (
                    isinstance(consumed_at, bool) or not isinstance(consumed_at, (int, float))
                    or not math.isfinite(consumed_at)
                ):
                    raise ValueError("consumed approval requires a finite consumed_at value")
                registry._consumed_at[record.approval_id] = float(consumed_at)
            elif consumed_at is not None:
                raise ValueError("non-consumed approval must not contain consumed_at")
            if record.approval_id in registry._records:
                raise ValueError("approval registry snapshot contains duplicate approval IDs")
            registry._records[record.approval_id] = record
            registry._status[record.approval_id] = status
        if any(not isinstance(event, dict) for event in events):
            raise TypeError("approval registry snapshot event must be an object")
        registry.events = [dict(event) for event in events]
        if (
            len(registry.events) != snapshot.get("event_count")
            or snapshot.get("audit_valid") is not True
            or not registry.audit_is_valid()
        ):
            raise ValueError("approval registry snapshot event audit is invalid")
        lifecycle: dict[str, list[dict[str, Any]]] = {}
        for event in registry.events:
            if not isinstance(event, dict) or not isinstance(event.get("payload"), dict):
                raise TypeError("approval registry snapshot event payload must be an object")
            event_type = event.get("event_type")
            if event_type not in {
                "APPROVAL_ISSUED", "APPROVAL_CONSUMED", "APPROVAL_REVOKED", "APPROVAL_EXPIRED",
            }:
                raise ValueError("approval registry snapshot contains an unknown event type")
            approval_id = event["payload"].get("approval_id")
            if approval_id not in registry._records:
                raise ValueError("approval registry event references an unknown approval")
            lifecycle.setdefault(approval_id, []).append(event)
        for approval_id, record in registry._records.items():
            history = lifecycle.get(approval_id, [])
            issued = [item for item in history if item["event_type"] == "APPROVAL_ISSUED"]
            terminal = [item for item in history if item["event_type"] != "APPROVAL_ISSUED"]
            if len(issued) != 1 or len(terminal) > 1:
                raise ValueError("approval registry lifecycle history is incomplete or duplicated")
            issue_payload = issued[0]["payload"]
            if (
                issue_payload.get("request_digest") != record.request_digest
                or issue_payload.get("approver_id") != record.approver_id
                or issue_payload.get("issued_at") != record.issued_at
                or issue_payload.get("expires_at") != record.expires_at
            ):
                raise ValueError("approval issue event does not match its signed record")
            status = registry._status[approval_id]
            expected_terminal = {
                "ISSUED": None, "CONSUMED": "APPROVAL_CONSUMED",
                "REVOKED": "APPROVAL_REVOKED", "EXPIRED": "APPROVAL_EXPIRED",
            }[status]
            if expected_terminal is None:
                if terminal:
                    raise ValueError("issued approval has an unexpected terminal event")
            elif len(terminal) != 1 or terminal[0]["event_type"] != expected_terminal:
                raise ValueError("approval status does not match its lifecycle event")
            elif status == "CONSUMED" and terminal[0]["payload"].get("consumed_at") != registry._consumed_at[approval_id]:
                raise ValueError("approval consumed_at does not match its lifecycle event")
        return registry

    @_synchronized
    def snapshot(self) -> dict[str, Any]:
        return {
            "schema": SCHEMA,
            "records": [self.record_snapshot(key) for key in self._records],
            "events": [dict(event) for event in self.events],
            "event_count": len(self.events),
            "audit_valid": self.audit_is_valid(),
        }

    @_synchronized
    def audit_is_valid(self) -> bool:
        previous = "0" * 64
        for index, event in enumerate(self.events):
            payload = {key: value for key, value in event.items() if key != "event_digest"}
            if event.get("sequence") != index or event.get("previous_digest") != previous:
                return False
            if event.get("event_digest") != _digest(payload):
                return False
            previous = event["event_digest"]
        return True

    def _record(self, event_type: str, payload: dict[str, Any]) -> None:
        event = {
            "sequence": len(self.events), "event_type": event_type,
            "payload": json.loads(_canonical(payload)),
            "previous_digest": self.events[-1]["event_digest"] if self.events else "0" * 64,
        }
        event["event_digest"] = _digest(event)
        self.events.append(event)
