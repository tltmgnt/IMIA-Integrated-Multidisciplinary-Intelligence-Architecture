"""Durable ALR scheduler replay, idempotency, conflict and concurrency tests."""
from concurrent.futures import ThreadPoolExecutor
import json
import sqlite3
from datetime import datetime, timedelta, timezone
from threading import Barrier, Lock

import pytest

from imia.alr_durable_scheduler import (
    DurableExperimentScheduler,
    SchedulerConflictError,
    SchedulerHistoryError,
)
from imia.alr_laboratory import ScheduleRequest
from imia.research_event_store import ResearchEventStore


NOW = datetime(2026, 12, 30, 12, 0, tzinfo=timezone.utc)


def request(experiment_id="exp-1", instrument="spectrometer-1", start=13, end=14, priority=0):
    return ScheduleRequest(
        experiment_id=experiment_id,
        instrument_ids=(instrument,),
        starts_at=(NOW + timedelta(hours=start)).isoformat(),
        ends_at=(NOW + timedelta(hours=end)).isoformat(),
        priority=priority,
    )


def scheduler(path, lab="lab-a"):
    return DurableExperimentScheduler(ResearchEventStore(path), lab)


def test_reservations_survive_scheduler_and_store_reopen(tmp_path):
    database = tmp_path / "lab.sqlite3"
    first = scheduler(database)
    created = first.schedule(request(), idempotency_key="submit-1", at=NOW)
    reopened = scheduler(database)
    assert reopened.list_reservations() == [created]
    report = reopened.verify()
    assert report["valid"] is True
    assert report["event_count"] == 1
    assert report["physical_execution_authorized"] is False


def test_durable_scheduler_rejects_overlapping_instrument_reservation(tmp_path):
    engine = scheduler(tmp_path / "lab.sqlite3")
    engine.schedule(request(), idempotency_key="one", at=NOW)
    with pytest.raises(SchedulerConflictError, match="scheduling conflict"):
        engine.schedule(
            request("exp-2", start=13, end=15),
            idempotency_key="two",
            at=NOW,
        )


def test_durable_scheduler_allows_nonoverlap_and_distinct_instruments(tmp_path):
    engine = scheduler(tmp_path / "lab.sqlite3")
    engine.schedule(request(), idempotency_key="one", at=NOW)
    engine.schedule(
        request("exp-2", start=14, end=15),
        idempotency_key="two",
        at=NOW,
    )
    engine.schedule(
        request("exp-3", instrument="microscope-1", start=13, end=14),
        idempotency_key="three",
        at=NOW,
    )
    assert len(engine.list_reservations()) == 3


def test_idempotent_replay_returns_same_reservation_after_restart(tmp_path):
    database = tmp_path / "lab.sqlite3"
    first = scheduler(database)
    created = first.schedule(request(), idempotency_key="retry-token", at=NOW)
    replayed = scheduler(database).schedule(
        request(), idempotency_key="retry-token", at=NOW
    )
    assert replayed == created
    assert len(scheduler(database).list_reservations()) == 1


def test_idempotent_retry_after_start_returns_original_reservation(tmp_path):
    database = tmp_path / "late-retry.sqlite3"
    engine = scheduler(database)
    created = engine.schedule(request(), idempotency_key="late-retry", at=NOW)

    # The scheduled start has passed, but this is a retry of an already
    # committed request, not a request to create a new reservation.
    retried = scheduler(database).schedule(
        request(),
        idempotency_key="late-retry",
        at=NOW + timedelta(hours=2),
    )

    assert retried == created
    assert len(scheduler(database).list_reservations()) == 1


def test_idempotency_key_cannot_be_reused_for_different_request(tmp_path):
    engine = scheduler(tmp_path / "lab.sqlite3")
    engine.schedule(request(), idempotency_key="same-key", at=NOW)
    with pytest.raises(SchedulerConflictError, match="different request"):
        engine.schedule(
            request("exp-2", instrument="microscope-1"),
            idempotency_key="same-key",
            at=NOW,
        )


def test_experiment_id_cannot_be_reserved_twice_with_new_key(tmp_path):
    engine = scheduler(tmp_path / "lab.sqlite3")
    engine.schedule(request(), idempotency_key="one", at=NOW)
    with pytest.raises(SchedulerConflictError, match="already has"):
        engine.schedule(request(), idempotency_key="two", at=NOW)


def test_cancellation_is_durable_and_only_before_start(tmp_path):
    database = tmp_path / "lab.sqlite3"
    engine = scheduler(database)
    engine.schedule(request(), idempotency_key="one", at=NOW)
    cancelled = engine.cancel(
        "exp-1", at=NOW, reason="operator cancelled", actor="reviewer-1"
    )
    assert cancelled["status"] == "CANCELLED"
    assert cancelled["cancellation"]["actor"] == "reviewer-1"
    replayed = scheduler(database).list_reservations()[0]
    assert replayed["status"] == "CANCELLED"
    assert replayed["cancellation"]["reason"] == "operator cancelled"
    with pytest.raises(ValueError, match="only RESERVED"):
        scheduler(database).cancel(
            "exp-1", at=NOW, reason="repeat", actor="reviewer-1"
        )


def test_cannot_cancel_at_or_after_reservation_start(tmp_path):
    engine = scheduler(tmp_path / "lab.sqlite3")
    engine.schedule(request(start=1, end=2), idempotency_key="one", at=NOW)
    with pytest.raises(ValueError, match="at or after its start"):
        engine.cancel(
            "exp-1", at=NOW + timedelta(hours=1),
            reason="too late", actor="reviewer-1",
        )


def test_new_reservation_must_start_in_the_future(tmp_path):
    engine = scheduler(tmp_path / "lab.sqlite3")
    with pytest.raises(ValueError, match="start in the future"):
        engine.schedule(
            request(start=0, end=1), idempotency_key="one", at=NOW
        )


def test_event_store_rejects_invalid_append_without_corrupting_existing_history(tmp_path):
    database = tmp_path / "lab.sqlite3"
    engine = scheduler(database)
    engine.schedule(request(), idempotency_key="one", at=NOW)
    with pytest.raises(Exception):
        engine.event_store.append_event(
            engine.session_id,
            {
                "sequence": 1,
                "event_type": "UNKNOWN",
                "payload": {},
                "previous_digest": "f" * 64,
                "event_digest": "0" * 64,
            },
        )
    assert engine.verify()["valid"] is True


def test_replay_quarantines_reservation_with_mismatched_request_digest(tmp_path):
    from imia.alr_durable_scheduler import _digest
    from imia.research_event_store import ZERO_DIGEST, event_digest

    engine = scheduler(tmp_path / "forged-request.sqlite3")
    reservation = {
        "experiment_id": "exp-forged",
        "instrument_ids": ["spectrometer-1"],
        "starts_at": (NOW + timedelta(hours=1)).isoformat(),
        "ends_at": (NOW + timedelta(hours=2)).isoformat(),
        "priority": 0,
        "status": "RESERVED",
        "idempotency_key": "forged-key",
        "request_digest": "0" * 64,
    }
    reservation["reservation_digest"] = _digest(reservation)
    event = {
        "sequence": 0,
        "event_type": "LAB_RESERVATION_CREATED",
        "payload": {
            "reservation": reservation,
            "idempotency_key": "forged-key",
            "request_digest": "0" * 64,
        },
        "previous_digest": ZERO_DIGEST,
    }
    event["event_digest"] = event_digest(event)
    engine.event_store.append_event(engine.session_id, event)

    with pytest.raises(SchedulerHistoryError, match="request digest"):
        engine.list_reservations()
    assert engine.verify()["valid"] is False


def test_unknown_event_type_in_verified_scheduler_stream_is_quarantined(tmp_path):
    engine = scheduler(tmp_path / "lab.sqlite3")
    event = {
        "sequence": 0,
        "event_type": "UNRECOGNIZED_EVENT",
        "payload": {},
        "previous_digest": "0" * 64,
    }
    from imia.research_event_store import event_digest
    event["event_digest"] = event_digest(event)
    engine.event_store.append_event(engine.session_id, event)
    with pytest.raises(SchedulerHistoryError, match="unknown event type"):
        engine.list_reservations()
    assert engine.verify()["valid"] is False


def test_two_concurrent_schedulers_cannot_reserve_same_resource_slot(tmp_path):
    database = tmp_path / "concurrent.sqlite3"
    barrier = Barrier(2)
    first_lock = Lock()

    class RacingStore(ResearchEventStore):
        def __init__(self, path):
            super().__init__(path)
            self.wait_once = True

        def append_event(self, session_id, event):
            should_wait = False
            with first_lock:
                if self.wait_once:
                    self.wait_once = False
                    should_wait = True
            if should_wait:
                barrier.wait(timeout=5)
            return super().append_event(session_id, event)

    engines = [
        DurableExperimentScheduler(RacingStore(database), "lab-race"),
        DurableExperimentScheduler(RacingStore(database), "lab-race"),
    ]

    def submit(index):
        return engines[index].schedule(
            request(f"race-{index}"), idempotency_key=f"race-key-{index}", at=NOW
        )

    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = [pool.submit(submit, index) for index in range(2)]
        results = []
        failures = []
        for future in futures:
            try:
                results.append(future.result(timeout=10))
            except Exception as exc:
                failures.append(exc)

    assert len(results) == 1
    assert len(failures) == 1
    assert isinstance(failures[0], SchedulerConflictError)
    final = DurableExperimentScheduler(ResearchEventStore(database), "lab-race")
    assert len(final.list_reservations()) == 1
    assert final.verify()["valid"] is True


def test_lab_sessions_are_isolated_by_lab_id(tmp_path):
    database = tmp_path / "multi-lab.sqlite3"
    lab_a = scheduler(database, "lab-a")
    lab_b = scheduler(database, "lab-b")
    lab_a.schedule(request(), idempotency_key="a", at=NOW)
    lab_b.schedule(request(), idempotency_key="b", at=NOW)
    assert len(lab_a.list_reservations()) == 1
    assert len(lab_b.list_reservations()) == 1
    assert lab_a.session_id != lab_b.session_id


def test_replay_quarantines_cancellation_missing_required_provenance(tmp_path):
    from imia.alr_durable_scheduler import _digest
    from imia.research_event_store import event_digest

    engine = scheduler(tmp_path / "forged-cancellation.sqlite3")
    created = engine.schedule(request(), idempotency_key="one", at=NOW)
    cancelled_state = dict(created)
    cancelled_state.pop("reservation_digest")
    cancelled_state["status"] = "CANCELLED"
    cancellation_digest = _digest(cancelled_state)
    events = engine.event_store.read_events(engine.session_id)
    event = {
        "sequence": len(events),
        "event_type": "LAB_RESERVATION_CANCELLED",
        "payload": {
            "experiment_id": "exp-1",
            "prior_reservation_digest": created["reservation_digest"],
            "reservation_digest": cancellation_digest,
            "reason": "operator cancellation",
            "cancelled_at": NOW.isoformat(),
        },
        "previous_digest": events[-1]["event_digest"],
    }
    event["event_digest"] = event_digest(event)
    engine.event_store.append_event(engine.session_id, event)

    with pytest.raises(SchedulerHistoryError, match="cancellation actor is missing"):
        engine.list_reservations()
    assert engine.verify()["valid"] is False


def test_actual_persisted_event_tampering_is_quarantined_read_only(tmp_path):
    database = tmp_path / "tampered-history.sqlite3"
    engine = scheduler(database)
    engine.schedule(request(), idempotency_key="one", at=NOW)

    with sqlite3.connect(database) as connection:
        row = connection.execute(
            "SELECT event_json FROM research_events WHERE session_id = ? AND sequence = 0",
            (engine.session_id,),
        ).fetchone()
        event = json.loads(row[0])
        event["payload"]["reservation"]["priority"] = 999
        connection.execute(
            "UPDATE research_events SET event_json = ? WHERE session_id = ? AND sequence = 0",
            (json.dumps(event, sort_keys=True, separators=(",", ":")), engine.session_id),
        )

    report = engine.verify()
    assert report["valid"] is False
    assert report["status"] == "QUARANTINE_READ_ONLY"
    with pytest.raises(SchedulerHistoryError):
        engine.list_reservations()
