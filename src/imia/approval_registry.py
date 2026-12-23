"""Signed, scoped, expiring and single-use operational approval records.

The host supplies the signing key and an approver-authentication callback. This
in-memory registry is an integration boundary, not an identity provider or durable
approval service.
"""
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
        return {"allowed": True, "decision": "APPROVAL_CONSUMED",
                "approval_id": approval_id, "approver_id": record.approver_id}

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

    @_synchronized
    def snapshot(self) -> dict[str, Any]:
        return {
            "schema": SCHEMA,
            "records": [self.record_snapshot(key) for key in self._records],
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
