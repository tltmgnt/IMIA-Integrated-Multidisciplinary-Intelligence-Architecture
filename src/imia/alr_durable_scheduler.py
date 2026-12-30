"""Crash-recoverable laboratory scheduling over IMIA's durable event journal.

Reservations are event-sourced in a dedicated ResearchEventStore session.
The event store's atomic append and hash-chain head provide optimistic
concurrency control: stale schedulers must reload and re-evaluate before retry.
No event in this module dispatches an instrument or authorizes physical work.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import time
from typing import Any

from imia.alr_laboratory import ScheduleRequest, _digest, _utc
from imia.research_event_store import (
    ZERO_DIGEST,
    ResearchEventIntegrityError,
    ResearchEventStore,
    event_digest,
)

_CREATED = "LAB_RESERVATION_CREATED"
_CANCELLED = "LAB_RESERVATION_CANCELLED"


class DurableSchedulerError(RuntimeError):
    """Base class for durable laboratory scheduler errors."""


class SchedulerConcurrencyError(DurableSchedulerError):
    """Raised when repeated optimistic appends cannot acquire a current event head."""


class SchedulerHistoryError(DurableSchedulerError):
    """Raised when the scheduler event stream cannot be safely replayed."""


class SchedulerConflictError(DurableSchedulerError):
    """Raised when an experiment or instrument reservation conflicts."""


@dataclass(frozen=True)
class DurableExperimentScheduler:
    """Durable event-sourced scheduler backed by ResearchEventStore.

    The scheduler's session is isolated by lab_id. All state is reconstructed
    from the verified event history on every operation; no in-memory reservation
    cache is authoritative. The append-only event store serializes concurrent
    writers through its transactional sequence/head checks.
    """

    event_store: ResearchEventStore
    lab_id: str
    max_append_retries: int = 5

    def __post_init__(self) -> None:
        if not isinstance(self.lab_id, str) or not self.lab_id.strip():
            raise ValueError("lab_id is required")
        if (isinstance(self.max_append_retries, bool)
                or not isinstance(self.max_append_retries, int)
                or self.max_append_retries < 1 or self.max_append_retries > 20):
            raise ValueError("max_append_retries must be an integer in [1, 20]")

    @property
    def session_id(self) -> str:
        return f"imia-alr-lab-scheduler:{self.lab_id}"

    @staticmethod
    def _request_payload(request: ScheduleRequest) -> dict[str, Any]:
        return {
            "experiment_id": request.experiment_id,
            "instrument_ids": sorted(request.instrument_ids),
            "starts_at": _utc(request.starts_at, "starts_at").isoformat(),
            "ends_at": _utc(request.ends_at, "ends_at").isoformat(),
            "priority": request.priority,
        }

    @staticmethod
    def _request_digest(payload: dict[str, Any]) -> str:
        return _digest(payload)

    def _replay(self) -> tuple[list[dict[str, Any]], dict[str, dict[str, Any]], dict[str, str]]:
        try:
            events = self.event_store.read_events(self.session_id)
        except (ResearchEventIntegrityError, ValueError, OSError) as exc:
            raise SchedulerHistoryError(
                "scheduler history failed integrity verification; quarantine read-only"
            ) from exc

        reservations: dict[str, dict[str, Any]] = {}
        idempotency: dict[str, str] = {}
        for event in events:
            event_type = event.get("event_type")
            payload = event.get("payload")
            if not isinstance(payload, dict):
                raise SchedulerHistoryError("scheduler event payload is not an object")
            if event_type == _CREATED:
                reservation = payload.get("reservation")
                key = payload.get("idempotency_key")
                request_digest = payload.get("request_digest")
                if (not isinstance(reservation, dict)
                        or not isinstance(reservation.get("experiment_id"), str)
                        or not isinstance(key, str) or not key
                        or not isinstance(request_digest, str) or len(request_digest) != 64):
                    raise SchedulerHistoryError("reservation-created event has invalid payload")
                if (reservation.get("idempotency_key") != key
                        or reservation.get("request_digest") != request_digest):
                    raise SchedulerHistoryError("reservation idempotency metadata does not match")
                claimed_reservation_digest = reservation.get("reservation_digest")
                reservation_payload = {
                    name: value for name, value in reservation.items()
                    if name != "reservation_digest"
                }
                if (not isinstance(claimed_reservation_digest, str)
                        or _digest(reservation_payload) != claimed_reservation_digest):
                    raise SchedulerHistoryError("reservation digest does not match replayed payload")
                experiment_id = reservation["experiment_id"]
                if experiment_id in reservations or key in idempotency:
                    raise SchedulerHistoryError("duplicate experiment or idempotency key in history")
                request_payload = {
                    "experiment_id": reservation.get("experiment_id"),
                    "instrument_ids": reservation.get("instrument_ids"),
                    "starts_at": reservation.get("starts_at"),
                    "ends_at": reservation.get("ends_at"),
                    "priority": reservation.get("priority"),
                }
                if _digest(request_payload) != request_digest:
                    raise SchedulerHistoryError(
                        "request digest does not match the normalized reservation payload"
                    )
                if reservation.get("status") != "RESERVED":
                    raise SchedulerHistoryError("created reservation must start RESERVED")
                reservations[experiment_id] = dict(reservation)
                idempotency[key] = experiment_id
            elif event_type == _CANCELLED:
                experiment_id = payload.get("experiment_id")
                reason = payload.get("reason")
                actor = payload.get("actor")
                cancelled_at = payload.get("cancelled_at")
                cancellation_digest = payload.get("reservation_digest")
                if not isinstance(experiment_id, str) or not experiment_id.strip():
                    raise SchedulerHistoryError("cancellation experiment_id is invalid")
                if not isinstance(reason, str) or not reason.strip():
                    raise SchedulerHistoryError("cancellation reason is missing")
                if not isinstance(actor, str) or not actor.strip():
                    raise SchedulerHistoryError("cancellation actor is missing")
                if not isinstance(cancelled_at, str) or not cancelled_at:
                    raise SchedulerHistoryError("cancellation timestamp is missing")
                try:
                    cancellation_time = datetime.fromisoformat(cancelled_at.replace("Z", "+00:00"))
                except ValueError as exc:
                    raise SchedulerHistoryError("cancellation timestamp is malformed") from exc
                if cancellation_time.tzinfo is None:
                    raise SchedulerHistoryError("cancellation timestamp must be timezone-aware")
                current = reservations.get(experiment_id)
                if current is None or current.get("status") != "RESERVED":
                    raise SchedulerHistoryError("cancellation does not follow an active reservation")
                if current.get("reservation_digest") != payload.get("prior_reservation_digest"):
                    raise SchedulerHistoryError("cancellation prior digest does not match reservation")
                if cancellation_time.astimezone(timezone.utc) >= _utc(current["starts_at"], "starts_at"):
                    raise SchedulerHistoryError("cancellation event occurs at or after reservation start")
                if (not isinstance(cancellation_digest, str)
                        or len(cancellation_digest) != 64
                        or any(char not in "0123456789abcdef" for char in cancellation_digest)):
                    raise SchedulerHistoryError("cancellation digest is invalid")
                current.pop("reservation_digest", None)
                current["status"] = "CANCELLED"
                if _digest(current) != cancellation_digest:
                    raise SchedulerHistoryError("cancellation digest does not match replayed state")
                current["reservation_digest"] = cancellation_digest
                current["cancellation"] = {
                    "reason": reason,
                    "actor": actor,
                    "cancelled_at": cancellation_time.astimezone(timezone.utc).isoformat(),
                }
            else:
                raise SchedulerHistoryError(f"unknown event type in scheduler stream: {event_type!r}")
        return events, reservations, idempotency

    def _append(self, events: list[dict[str, Any]], event_type: str, payload: dict[str, Any]) -> None:
        previous = events[-1]["event_digest"] if events else ZERO_DIGEST
        event: dict[str, Any] = {
            "sequence": len(events),
            "event_type": event_type,
            "payload": payload,
            "previous_digest": previous,
        }
        event["event_digest"] = event_digest(event)
        self.event_store.append_event(self.session_id, event)

    def schedule(
        self,
        request: ScheduleRequest,
        *,
        idempotency_key: str,
        at: datetime | None = None,
    ) -> dict[str, Any]:
        errors = request.validate()
        if errors:
            raise ValueError("; ".join(errors))
        if not isinstance(idempotency_key, str) or not idempotency_key.strip():
            raise ValueError("idempotency_key is required")
        now = at or datetime.now(timezone.utc)
        if now.tzinfo is None:
            raise ValueError("schedule time must be timezone-aware")
        start = _utc(request.starts_at, "starts_at")
        end = _utc(request.ends_at, "ends_at")
        request_payload = self._request_payload(request)
        request_digest = self._request_digest(request_payload)

        # Idempotency applies to a previously committed request regardless of
        # how much wall-clock time has elapsed since its scheduled start. Check
        # the durable journal before enforcing the future-start rule for a new
        # reservation; otherwise a delayed network retry is incorrectly rejected.
        events, reservations, idempotency = self._replay()
        if idempotency_key in idempotency:
            existing_id = idempotency[idempotency_key]
            existing = reservations[existing_id]
            if existing.get("request_digest") != request_digest:
                raise SchedulerConflictError(
                    "idempotency key was already used for a different request"
                )
            return dict(existing)
        if start <= now.astimezone(timezone.utc):
            raise ValueError("new reservation must start in the future")

        for attempt in range(self.max_append_retries):
            if attempt:
                events, reservations, idempotency = self._replay()
                if idempotency_key in idempotency:
                    existing_id = idempotency[idempotency_key]
                    existing = reservations[existing_id]
                    if existing.get("request_digest") != request_digest:
                        raise SchedulerConflictError(
                            "idempotency key was already used for a different request"
                        )
                    return dict(existing)
            if request.experiment_id in reservations:
                raise SchedulerConflictError("experiment already has a durable reservation")
            for existing in reservations.values():
                if existing["status"] != "RESERVED":
                    continue
                overlap = (
                    start < _utc(existing["ends_at"], "ends_at")
                    and _utc(existing["starts_at"], "starts_at") < end
                )
                shared = set(request.instrument_ids) & set(existing["instrument_ids"])
                if overlap and shared:
                    raise SchedulerConflictError(
                        "instrument scheduling conflict: " + ", ".join(sorted(shared))
                    )
            reservation: dict[str, Any] = {
                **request_payload,
                "status": "RESERVED",
                "idempotency_key": idempotency_key,
                "request_digest": request_digest,
            }
            reservation["reservation_digest"] = _digest(reservation)
            try:
                self._append(events, _CREATED, {
                    "reservation": reservation,
                    "idempotency_key": idempotency_key,
                    "request_digest": request_digest,
                })
                return dict(reservation)
            except ResearchEventIntegrityError:
                if attempt + 1 == self.max_append_retries:
                    break
                time.sleep(min(0.005 * (2 ** attempt), 0.05))
        raise SchedulerConcurrencyError(
            "reservation append repeatedly lost the event-head race; reload and retry"
        )

    def cancel(
        self,
        experiment_id: str,
        *,
        at: datetime | None = None,
        reason: str,
        actor: str,
    ) -> dict[str, Any]:
        if not isinstance(experiment_id, str) or not experiment_id.strip():
            raise ValueError("experiment_id is required")
        if not isinstance(reason, str) or not reason.strip():
            raise ValueError("cancellation reason is required")
        if not isinstance(actor, str) or not actor.strip():
            raise ValueError("cancellation actor is required")
        now = at or datetime.now(timezone.utc)
        if now.tzinfo is None:
            raise ValueError("cancellation time must be timezone-aware")
        for attempt in range(self.max_append_retries):
            events, reservations, _ = self._replay()
            current = reservations.get(experiment_id)
            if current is None:
                raise KeyError(f"unknown experiment reservation: {experiment_id}")
            if current["status"] != "RESERVED":
                raise ValueError("only RESERVED experiments may be cancelled")
            if now.astimezone(timezone.utc) >= _utc(current["starts_at"], "starts_at"):
                raise ValueError("reservation cannot be cancelled at or after its start")
            updated = dict(current)
            updated["status"] = "CANCELLED"
            updated.pop("reservation_digest", None)
            cancellation_digest = _digest(updated)
            try:
                self._append(events, _CANCELLED, {
                    "experiment_id": experiment_id,
                    "prior_reservation_digest": current["reservation_digest"],
                    "reservation_digest": cancellation_digest,
                    "reason": reason,
                    "actor": actor,
                    "cancelled_at": now.astimezone(timezone.utc).isoformat(),
                })
                return {
                    **updated,
                    "reservation_digest": cancellation_digest,
                    "cancellation": {
                        "reason": reason,
                        "actor": actor,
                        "cancelled_at": now.astimezone(timezone.utc).isoformat(),
                    },
                }
            except ResearchEventIntegrityError:
                if attempt + 1 == self.max_append_retries:
                    break
                time.sleep(min(0.005 * (2 ** attempt), 0.05))
        raise SchedulerConcurrencyError(
            "cancellation append repeatedly lost the event-head race; reload and retry"
        )

    def list_reservations(self) -> list[dict[str, Any]]:
        _, reservations, _ = self._replay()
        return sorted(
            (dict(item) for item in reservations.values()),
            key=lambda item: (item["starts_at"], -item["priority"], item["experiment_id"]),
        )

    def verify(self) -> dict[str, Any]:
        try:
            report = self.event_store.verify(self.session_id)
            events, reservations, _ = self._replay()
        except (ResearchEventIntegrityError, SchedulerHistoryError, ValueError, OSError) as exc:
            return {
                "valid": False,
                "status": "QUARANTINE_READ_ONLY",
                "errors": [str(exc)],
                "scientific_truth_established": False,
            }
        return {
            "valid": True,
            "status": "CLEAN",
            "event_count": len(events),
            "reservation_count": len(reservations),
            "head_digest": report["head_digest"],
            "storage_mutated": False,
            "scientific_truth_established": False,
            "physical_execution_authorized": False,
        }
