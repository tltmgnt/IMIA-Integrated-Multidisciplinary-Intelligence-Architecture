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

from imia.durable_approval_guard import DurableApprovalConsumptionGuard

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
        authorize_recovery: Callable[[str, str], bool] | None = None,
        clock: Callable[[], float] = time.time,
        durable_consumption_guard: DurableApprovalConsumptionGuard | None = None,
    ) -> None:
        if not isinstance(signing_key, bytes) or len(signing_key) < 32:
            raise ValueError("signing_key must contain at least 32 bytes")
        if not callable(authorize_approver):
            raise TypeError("authorize_approver must be callable")
        if authorize_recovery is not None and not callable(authorize_recovery):
            raise TypeError("authorize_recovery must be callable when provided")
        if not callable(clock):
            raise TypeError("clock must be callable")
        self._lock = RLock()
        self._signing_key = signing_key
        self._authorize_approver = authorize_approver
        self._authorize_recovery = authorize_recovery
        self._clock = clock
        if (durable_consumption_guard is not None
                and not isinstance(durable_consumption_guard, DurableApprovalConsumptionGuard)):
            raise TypeError("durable_consumption_guard must be a DurableApprovalConsumptionGuard")
        self._durable_consumption_guard = durable_consumption_guard
        self._records: dict[str, ApprovalRecord] = {}
        self._status: dict[str, str] = {}
        self._consumed_at: dict[str, float] = {}
        # Process-local observation only; never serialized as signed lifecycle history.
        self._reconciliation: dict[str, dict[str, Any]] = {}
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
        if self._durable_consumption_guard is not None:
            reconciliation = self._reconcile_durable_projection_unlocked(approval_id)
            if reconciliation.get("status", "").startswith("QUARANTINED_"):
                if reconciliation.get("receipt_present") is True:
                    decision = (
                        "APPROVAL_ALREADY_CONSUMED"
                        if reconciliation.get("receipt_matches") is True
                        else "APPROVAL_DURABLE_RECEIPT_CONFLICT"
                    )
                else:
                    decision = "APPROVAL_RECONCILIATION_QUARANTINED"
                return {
                    "allowed": False,
                    "decision": decision,
                    "approval_id": approval_id,
                    "reconciliation_status": reconciliation["status"],
                }
            if reconciliation.get("receipt_present") is True:
                return {
                    "allowed": False,
                    "decision": "APPROVAL_ALREADY_CONSUMED",
                    "approval_id": approval_id,
                    "reconciliation_status": reconciliation["status"],
                }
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
        if self._durable_consumption_guard is not None:
            durable_result = self._durable_consumption_guard.consume(
                approval_id,
                request_digest=request_digest,
                consumer_id=consumer_id,
                consumed_at=float(current),
            )
            if durable_result.get("allowed") is not True:
                # The guard may have lost a race to another process. Re-read through
                # the integrity-checked path so the local projection records the fact.
                reconciliation = self._reconcile_durable_projection_unlocked(approval_id)
                return {
                    **durable_result,
                    "reconciliation_status": reconciliation["status"],
                }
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

    def _reconcile_durable_projection_unlocked(
        self, approval_id: str,
    ) -> dict[str, Any]:
        """Reconcile the local projection against a verified durable receipt.

        This updates only a process-local overlay. It never rewrites signed status,
        appends an audit event, or interprets a failed lookup as receipt absence.
        """
        if self._durable_consumption_guard is None:
            return {"approval_id": approval_id, "status": "DURABLE_GUARD_NOT_CONFIGURED"}
        record = self._records.get(approval_id)
        if record is None:
            return {"approval_id": approval_id, "status": "APPROVAL_NOT_FOUND"}
        receipt = self._durable_consumption_guard.verified_lookup(approval_id)
        previous = self._reconciliation.get(approval_id)
        # Quarantine is sticky for the lifetime of this registry instance. A
        # later observation must not silently clear a prior contradiction.
        if previous and previous.get("status", "").startswith("QUARANTINED_"):
            if previous.get("receipt_present") is True and receipt is None:
                result = {
                    "approval_id": approval_id,
                    "status": "QUARANTINED_DURABLE_RECEIPT_DISAPPEARED",
                    "receipt_present": False,
                    "receipt_matches": False,
                }
                self._reconciliation[approval_id] = result
                return dict(result)
            return dict(previous)
        if receipt is None:
            consumption_event = next(
                (
                    event for event in self.events
                    if event.get("event_type") == "APPROVAL_CONSUMED"
                    and isinstance(event.get("payload"), dict)
                    and event["payload"].get("approval_id") == approval_id
                    and event["payload"].get("request_digest") == record.request_digest
                ),
                None,
            )
            if not self.audit_is_valid():
                status = "QUARANTINED_INVALID_SIGNED_AUDIT"
            elif self._status.get(approval_id) == "CONSUMED" or consumption_event is not None:
                status = "QUARANTINED_DURABLE_RECEIPT_MISSING_FOR_SIGNED_CONSUMPTION"
            else:
                status = "NO_DURABLE_CONSUMPTION_OBSERVED"
            result = {
                "approval_id": approval_id,
                "status": status,
                "receipt_present": False,
                "receipt_matches": False,
            }
            self._reconciliation[approval_id] = result
            return dict(result)

        required = {"approval_id", "request_digest", "consumer_id", "consumed_at"}
        valid_shape = isinstance(receipt, Mapping) and set(receipt) == required
        valid_timestamp = (
            valid_shape
            and not isinstance(receipt.get("consumed_at"), bool)
            and isinstance(receipt.get("consumed_at"), (int, float))
            and math.isfinite(receipt.get("consumed_at"))
        )
        valid_identity = (
            valid_shape
            and receipt.get("approval_id") == approval_id
            and isinstance(receipt.get("consumer_id"), str)
            and bool(receipt.get("consumer_id").strip())
        )
        valid_digest = (
            valid_shape
            and isinstance(receipt.get("request_digest"), str)
            and len(receipt.get("request_digest")) == 64
            and all(ch in "0123456789abcdef" for ch in receipt.get("request_digest"))
        )
        if not (valid_timestamp and valid_identity and valid_digest):
            result = {
                "approval_id": approval_id,
                "status": "QUARANTINED_MALFORMED_DURABLE_RECEIPT",
                "receipt_present": True,
                "receipt_matches": False,
                "receipt_observation": "MALFORMED",
            }
        elif not hmac.compare_digest(receipt["request_digest"], record.request_digest):
            result = {
                "approval_id": approval_id,
                "status": "QUARANTINED_DURABLE_RECEIPT_CONFLICT",
                "receipt_present": True,
                "receipt_matches": False,
                "receipt_request_digest": receipt["request_digest"],
            }
        else:
            consumption_event = next(
                (
                    event for event in self.events
                    if event.get("event_type") == "APPROVAL_CONSUMED"
                    and isinstance(event.get("payload"), dict)
                    and event["payload"].get("approval_id") == approval_id
                    and event["payload"].get("request_digest") == record.request_digest
                ),
                None,
            )
            if not self.audit_is_valid():
                status = "QUARANTINED_INVALID_SIGNED_AUDIT"
            elif self._status.get(approval_id) == "CONSUMED" and consumption_event is not None:
                signed_payload = consumption_event["payload"]
                signed_consumer = signed_payload.get("consumer_id")
                signed_consumed_at = signed_payload.get("consumed_at")
                receipt_matches_audit = (
                    isinstance(signed_consumer, str)
                    and signed_consumer == receipt["consumer_id"]
                    and not isinstance(signed_consumed_at, bool)
                    and isinstance(signed_consumed_at, (int, float))
                    and math.isfinite(signed_consumed_at)
                    and float(signed_consumed_at) == float(receipt["consumed_at"])
                )
                status = (
                    "CONSISTENT_DURABLE_CONSUMPTION"
                    if receipt_matches_audit
                    else "QUARANTINED_DURABLE_RECEIPT_AUDIT_CONFLICT"
                )
            else:
                status = "QUARANTINED_DURABLE_CONSUMPTION_AUDIT_GAP"
            result = {
                "approval_id": approval_id,
                "status": status,
                "receipt_present": True,
                "receipt_matches": True,
                "receipt_consumer_id": receipt["consumer_id"],
                "receipt_consumed_at": float(receipt["consumed_at"]),
                "receipt_request_digest": receipt["request_digest"],
            }
        self._reconciliation[approval_id] = result
        return dict(result)

    @_synchronized
    def reconcile_durable_projection(self, approval_id: str) -> dict[str, Any]:
        """Expose verified reconciliation without rewriting signed audit history."""
        if not isinstance(approval_id, str) or not approval_id:
            raise KeyError("unknown approval record")
        if approval_id not in self._records:
            raise KeyError("unknown approval record")
        return self._reconcile_durable_projection_unlocked(approval_id)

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
            "reconciliation": dict(self._reconciliation.get(
                approval_id, {"status": "NOT_CHECKED"},
            )),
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
    def recovery_snapshot(self) -> dict[str, Any]:
        """Export signed records and the complete audit chain; never export the key."""
        payload = {
            "schema": "imia.approval-registry-recovery.v1",
            "records": [
                {
                    **asdict(self._records[key]),
                    "status": self._status.get(key, "UNKNOWN"),
                    "consumed_at": self._consumed_at.get(key),
                }
                for key in sorted(self._records)
            ],
            "events": [dict(event) for event in self.events],
        }
        snapshot_hmac = hmac.new(
            self._signing_key, _canonical(payload), hashlib.sha256,
        ).hexdigest()
        return {**payload, "snapshot_hmac": snapshot_hmac}

    @_synchronized
    def restore_verified_snapshot(self, snapshot: dict[str, Any]) -> ApprovalRegistry:
        """Validate and restore a historical snapshot with this host-held trust root."""
        return type(self).from_recovery_snapshot(
            snapshot,
            signing_key=self._signing_key,
            authorize_approver=self._authorize_approver,
            authorize_recovery=self._authorize_recovery,
            clock=self._clock,
            durable_consumption_guard=self._durable_consumption_guard,
        )

    @classmethod
    def from_recovery_snapshot(
        cls,
        snapshot: dict[str, Any],
        *,
        signing_key: bytes,
        authorize_approver: Callable[[str, str], bool],
        authorize_recovery: Callable[[str, str], bool] | None = None,
        clock: Callable[[], float] = time.time,
        durable_consumption_guard: DurableApprovalConsumptionGuard | None = None,
    ) -> ApprovalRegistry:
        """Restore only after validating HMACs, event-chain integrity and lifecycle state.

        The signing key and identity authorizer are supplied by the host; neither is
        serialized. Restored records retain consumed/revoked/expired status.
        """
        if not isinstance(snapshot, dict) or set(snapshot) != {
            "schema", "records", "events", "snapshot_hmac",
        }:
            raise ValueError("approval recovery snapshot fields are invalid")
        payload = {key: snapshot[key] for key in ("schema", "records", "events")}
        expected_snapshot_hmac = hmac.new(
            signing_key, _canonical(payload), hashlib.sha256,
        ).hexdigest()
        supplied_snapshot_hmac = snapshot["snapshot_hmac"]
        if (not isinstance(supplied_snapshot_hmac, str)
                or not hmac.compare_digest(expected_snapshot_hmac, supplied_snapshot_hmac)):
            raise ValueError("approval recovery snapshot HMAC is invalid")
        if snapshot["schema"] != "imia.approval-registry-recovery.v1":
            raise ValueError("unsupported approval recovery schema")
        if not isinstance(snapshot["records"], list) or not isinstance(snapshot["events"], list):
            raise TypeError("approval recovery records and events must be lists")

        registry = cls(
            signing_key=signing_key,
            authorize_approver=authorize_approver,
            authorize_recovery=authorize_recovery,
            clock=clock,
            durable_consumption_guard=durable_consumption_guard,
        )
        previous = "0" * 64
        issued_events: dict[str, dict[str, Any]] = {}
        terminal_events: dict[str, tuple[str, dict[str, Any]]] = {}
        for index, event in enumerate(snapshot["events"]):
            if not isinstance(event, dict) or set(event) != {
                "sequence", "event_type", "payload", "previous_digest", "event_digest",
            }:
                raise ValueError("approval audit event fields are invalid")
            payload = {key: value for key, value in event.items() if key != "event_digest"}
            if (event["sequence"] != index or event["previous_digest"] != previous
                    or not hmac.compare_digest(event["event_digest"], _digest(payload))):
                raise ValueError("approval audit chain is invalid")
            event_type = event["event_type"]
            body = event["payload"]
            if not isinstance(body, dict) or not isinstance(body.get("approval_id"), str):
                raise TypeError("approval audit payload is invalid")
            approval_id = body["approval_id"]
            if event_type == "APPROVAL_ISSUED":
                if approval_id in issued_events or approval_id in terminal_events:
                    raise ValueError("duplicate approval issuance event")
                issued_events[approval_id] = body
            elif event_type in {"APPROVAL_CONSUMED", "APPROVAL_CONSUMPTION_RECOVERY_RECORDED", "APPROVAL_REVOKED", "APPROVAL_EXPIRED"}:
                if approval_id not in issued_events or approval_id in terminal_events:
                    raise ValueError("invalid or duplicate approval lifecycle transition")
                terminal_events[approval_id] = (event_type, body)
            else:
                raise ValueError("unsupported approval audit event")
            previous = event["event_digest"]

        seen: set[str] = set()
        for raw in snapshot["records"]:
            if not isinstance(raw, dict) or set(raw) != {
                "approval_id", "request_digest", "approver_id", "reason",
                "issued_at", "expires_at", "signature", "status", "consumed_at",
            }:
                raise ValueError("approval record fields are invalid")
            record = ApprovalRecord(
                approval_id=raw["approval_id"],
                request_digest=raw["request_digest"],
                approver_id=raw["approver_id"],
                reason=raw["reason"],
                issued_at=raw["issued_at"],
                expires_at=raw["expires_at"],
                signature=raw["signature"],
            )
            if not record.approval_id or record.approval_id in seen:
                raise ValueError("duplicate or empty approval id")
            seen.add(record.approval_id)
            expected = hmac.new(
                signing_key, _canonical(record.signed_payload()), hashlib.sha256,
            ).hexdigest()
            if not hmac.compare_digest(expected, record.signature):
                raise ValueError("approval record HMAC is invalid")
            issued = issued_events.get(record.approval_id)
            if issued is None or issued != {
                "approval_id": record.approval_id,
                "request_digest": record.request_digest,
                "approver_id": record.approver_id,
                "reason_digest": _digest(record.reason),
                "issued_at": record.issued_at,
                "expires_at": record.expires_at,
            }:
                raise ValueError("approval record does not match issuance audit")
            terminal = terminal_events.get(record.approval_id)
            status = "ISSUED"
            consumed_at = None
            if terminal is not None:
                event_type, body = terminal
                status = {
                    "APPROVAL_CONSUMED": "CONSUMED",
                    "APPROVAL_CONSUMPTION_RECOVERY_RECORDED": "CONSUMED",
                    "APPROVAL_REVOKED": "REVOKED",
                    "APPROVAL_EXPIRED": "EXPIRED",
                }[event_type]
                if event_type in {"APPROVAL_CONSUMED", "APPROVAL_CONSUMPTION_RECOVERY_RECORDED"}:
                    if body.get("request_digest") != record.request_digest:
                        raise ValueError("consumption request does not match approval")
                    consumed_at = body.get("consumed_at")
                    if (isinstance(consumed_at, bool) or not isinstance(consumed_at, (int, float))
                            or not math.isfinite(consumed_at)):
                        raise ValueError("consumption timestamp is invalid")
                    if event_type == "APPROVAL_CONSUMPTION_RECOVERY_RECORDED":
                        recovered_by = body.get("recovered_by")
                        recovered_at = body.get("recovered_at")
                        receipt_digest = body.get("durable_receipt_digest")
                        if not isinstance(recovered_by, str) or not recovered_by.strip():
                            raise ValueError("recovery actor is invalid")
                        if (isinstance(recovered_at, bool)
                                or not isinstance(recovered_at, (int, float))
                                or not math.isfinite(recovered_at)
                                or recovered_at < consumed_at):
                            raise ValueError("recovery observation timestamp is invalid")
                        if (not isinstance(receipt_digest, str) or len(receipt_digest) != 64
                                or any(ch not in "0123456789abcdef" for ch in receipt_digest)):
                            raise ValueError("recovery receipt digest is invalid")
                elif event_type == "APPROVAL_EXPIRED":
                    observed_at = body.get("observed_at")
                    if (isinstance(observed_at, bool) or not isinstance(observed_at, (int, float))
                            or not math.isfinite(observed_at) or observed_at < record.expires_at):
                        raise ValueError("expiration event is invalid")
            if raw["status"] != status or raw["consumed_at"] != consumed_at:
                raise ValueError("approval snapshot status disagrees with audit history")
            registry._records[record.approval_id] = record
            registry._status[record.approval_id] = status
            if consumed_at is not None:
                registry._consumed_at[record.approval_id] = float(consumed_at)

        if seen != set(issued_events) or set(terminal_events) - seen:
            raise ValueError("approval records and audit events do not correspond")
        registry.events = [dict(event) for event in snapshot["events"]]
        if not registry.audit_is_valid():
            raise ValueError("restored approval audit failed verification")
        if registry._durable_consumption_guard is not None:
            # A restored ISSUED snapshot may predate a committed durable receipt.
            # Reconcile before returning the registry to its caller.
            for approval_id in sorted(registry._records):
                registry._reconcile_durable_projection_unlocked(approval_id)
        return registry

    @_synchronized
    def reconcile_durable_consumption(self, approval_id: str) -> dict[str, Any]:
        """Classify durable-consumption/audit agreement without mutating either store.

        A durable receipt can prove the one-time claim was committed, but it
        cannot recreate the missing historical signed audit event. Divergence
        is therefore reported for explicit, separately governed recovery.
        """
        if not isinstance(approval_id, str) or not approval_id:
            return {"status": "APPROVAL_NOT_FOUND", "approval_id": approval_id}
        record = self._records.get(approval_id)
        if record is None:
            return {"status": "APPROVAL_NOT_FOUND", "approval_id": approval_id}
        if self._durable_consumption_guard is None:
            return {"status": "DURABLE_GUARD_UNAVAILABLE", "approval_id": approval_id}

        expected_signature = hmac.new(
            self._signing_key, _canonical(record.signed_payload()), hashlib.sha256,
        ).hexdigest()
        if not hmac.compare_digest(expected_signature, record.signature):
            return {"status": "APPROVAL_SIGNATURE_INVALID", "approval_id": approval_id}

        # Re-run the complete snapshot validator: hash-chain validity alone is
        # insufficient because lifecycle ordering and record/event agreement
        # must also be checked before using the audit projection.
        try:
            validated = type(self).from_recovery_snapshot(
                self.recovery_snapshot(),
                signing_key=self._signing_key,
                authorize_approver=self._authorize_approver,
                clock=self._clock,
            )
        except (ValueError, TypeError, KeyError, AttributeError, OverflowError):
            return {"status": "AUDIT_CHAIN_INVALID", "approval_id": approval_id}

        # Reader errors deliberately propagate. Treating an unreadable store as
        # an absent receipt would incorrectly authorize a retry.
        receipt = self._durable_consumption_guard.verified_lookup(approval_id)
        audit_status = validated._status[approval_id]
        consumed_event = next(
            (
                event["payload"] for event in validated.events
                if event["event_type"] in {
                    "APPROVAL_CONSUMED", "APPROVAL_CONSUMPTION_RECOVERY_RECORDED",
                }
                and event["payload"].get("approval_id") == approval_id
            ),
            None,
        )

        if receipt is None:
            status = (
                "AUDIT_WITHOUT_DURABLE_RECEIPT"
                if audit_status == "CONSUMED" else "NO_DURABLE_RECEIPT"
            )
            return {
                "status": status,
                "approval_id": approval_id,
                "audit_status": audit_status,
            }

        required_receipt_fields = {
            "approval_id", "request_digest", "consumer_id", "consumed_at",
        }
        if not isinstance(receipt, Mapping) or set(receipt) != required_receipt_fields:
            return {"status": "DURABLE_RECEIPT_INVALID", "approval_id": approval_id}
        receipt_digest = receipt.get("request_digest")
        receipt_consumer = receipt.get("consumer_id")
        receipt_time = receipt.get("consumed_at")
        valid_digest = (
            isinstance(receipt_digest, str)
            and len(receipt_digest) == 64
            and all(ch in "0123456789abcdef" for ch in receipt_digest)
        )
        valid_consumer = (
            isinstance(receipt_consumer, str) and bool(receipt_consumer.strip())
        )
        valid_time = (
            not isinstance(receipt_time, bool)
            and isinstance(receipt_time, (int, float))
            and math.isfinite(receipt_time)
        )
        if (
            receipt.get("approval_id") != approval_id
            or not valid_digest
            or not valid_consumer
            or not valid_time
        ):
            return {"status": "DURABLE_RECEIPT_INVALID", "approval_id": approval_id}
        if not hmac.compare_digest(receipt_digest, record.request_digest):
            return {"status": "REQUEST_DIGEST_CONFLICT", "approval_id": approval_id}

        if consumed_event is not None:
            matches = (
                consumed_event.get("request_digest") == receipt.get("request_digest")
                and consumed_event.get("consumer_id") == receipt.get("consumer_id")
                and consumed_event.get("consumed_at") == receipt.get("consumed_at")
                and (
                    consumed_event.get("durable_receipt_digest") == _digest(dict(receipt))
                    if any(
                        event["event_type"] == "APPROVAL_CONSUMPTION_RECOVERY_RECORDED"
                        and event["payload"] is consumed_event
                        for event in validated.events
                    ) else True
                )
            )
            return {
                "status": "ALREADY_CONSISTENT" if matches else "RECEIPT_AUDIT_CONFLICT",
                "approval_id": approval_id,
                "audit_status": audit_status,
            }

        if audit_status != "ISSUED":
            return {
                "status": "RECEIPT_AUDIT_CONFLICT",
                "approval_id": approval_id,
                "audit_status": audit_status,
            }
        return {
            "status": "DURABLE_CONSUMPTION_AHEAD_OF_REGISTRY",
            "approval_id": approval_id,
            "audit_status": audit_status,
            "durable_receipt": dict(receipt),
        }

    @_synchronized
    def recover_durable_consumption(
        self,
        approval_id: str,
        *,
        recovered_by: str,
        now: float | None = None,
    ) -> dict[str, Any]:
        """Append an explicitly authorized recovery observation for a durable receipt.

        This is a new event at recovery time, not a reconstructed historical
        APPROVAL_CONSUMED event. The original receipt timestamp and digest are
        retained verbatim in the recovery record.
        """
        if not isinstance(recovered_by, str) or not recovered_by.strip():
            raise ValueError("recovered_by must be non-empty")
        reconciliation = self.reconcile_durable_consumption(approval_id)
        if reconciliation["status"] == "ALREADY_CONSISTENT":
            return {
                "recovered": False,
                "decision": "ALREADY_CONSISTENT",
                "approval_id": approval_id,
            }
        if reconciliation["status"] != "DURABLE_CONSUMPTION_AHEAD_OF_REGISTRY":
            return {
                "recovered": False,
                "decision": reconciliation["status"],
                "approval_id": approval_id,
            }

        record = self._records[approval_id]
        if self._authorize_recovery is None:
            raise PermissionError("a dedicated recovery authorizer is required")
        try:
            authorized = self._authorize_recovery(recovered_by, record.request_digest)
        except Exception as exc:
            raise PermissionError("recovery authorization check failed") from exc
        if authorized is not True:
            raise PermissionError("recovery actor is not authorized")

        # Re-read after authorization; the durable receipt, not the earlier
        # classification result, is the value bound into the recovery event.
        receipt = self._durable_consumption_guard.verified_lookup(approval_id)
        if receipt is None or not isinstance(receipt, Mapping):
            return {"recovered": False, "decision": "DURABLE_RECEIPT_CHANGED", "approval_id": approval_id}
        required = {"approval_id", "request_digest", "consumer_id", "consumed_at"}
        if set(receipt) != required or receipt.get("approval_id") != approval_id:
            return {"recovered": False, "decision": "DURABLE_RECEIPT_INVALID", "approval_id": approval_id}
        if (receipt.get("request_digest") != record.request_digest
                or not isinstance(receipt.get("consumer_id"), str)
                or not receipt.get("consumer_id", "").strip()
                or isinstance(receipt.get("consumed_at"), bool)
                or not isinstance(receipt.get("consumed_at"), (int, float))
                or not math.isfinite(receipt["consumed_at"])):
            return {"recovered": False, "decision": "DURABLE_RECEIPT_INVALID", "approval_id": approval_id}

        observed = self._clock() if now is None else now
        if (isinstance(observed, bool) or not isinstance(observed, (int, float))
                or not math.isfinite(observed) or observed < receipt["consumed_at"]):
            raise ValueError("recovery observation time must be finite and not precede consumption")

        self._record("APPROVAL_CONSUMPTION_RECOVERY_RECORDED", {
            "approval_id": approval_id,
            "request_digest": record.request_digest,
            "consumer_id": receipt["consumer_id"],
            "consumed_at": float(receipt["consumed_at"]),
            "durable_receipt_digest": _digest(dict(receipt)),
            "recovered_by": recovered_by,
            "recovered_at": float(observed),
        })
        self._status[approval_id] = "CONSUMED"
        self._consumed_at[approval_id] = float(receipt["consumed_at"])
        return {
            "recovered": True,
            "decision": "RECOVERY_RECORDED",
            "approval_id": approval_id,
            "consumed_at": float(receipt["consumed_at"]),
            "recovered_at": float(observed),
            "recovery_event_digest": self.events[-1]["event_digest"],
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
