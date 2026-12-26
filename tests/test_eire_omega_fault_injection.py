"""Fault-injection and concurrency tests for EIRE-Ω's local SQLite journal."""
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest

from imia.eire_omega import Event, EventState, Severity, SQLiteEventStore


def event(event_id="event-1", key="idem-1", *, scope=("module-a",)):
    return Event(
        event_id=event_id,
        event_type="fault_injection_test",
        severity=Severity.RECOVERABLE,
        source_id="fault-test",
        scope=scope,
        state=EventState.DETECTED,
        idempotency_key=key,
    )


def test_concurrent_distinct_events_are_all_committed_in_sequence(tmp_path):
    store = SQLiteEventStore(tmp_path / "concurrent.sqlite")
    events = [event(f"event-{i}", f"key-{i}") for i in range(32)]
    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(store.append, events))
    assert all(results)
    replay = store.replay()
    assert len(replay) == 32
    sequences = [row["sequence"] for row in replay]
    assert sequences == sorted(sequences)
    assert len(set(sequences)) == 32


def test_concurrent_identical_retries_commit_exactly_once(tmp_path):
    store = SQLiteEventStore(tmp_path / "same-key.sqlite")
    candidate = event()
    with ThreadPoolExecutor(max_workers=12) as pool:
        results = list(pool.map(lambda _: store.append(candidate), range(24)))
    assert sum(results) == 1
    assert len(store.replay()) == 1


def test_idempotency_key_reuse_with_different_payload_is_rejected(tmp_path):
    store = SQLiteEventStore(tmp_path / "conflict.sqlite")
    assert store.append(event())
    conflicting = event(event_id="different-event", key="idem-1", scope=("module-b",))
    with pytest.raises(ValueError, match="conflicting event payload"):
        store.append(conflicting)
    assert len(store.replay()) == 1


def test_committed_event_survives_abrupt_process_exit(tmp_path):
    db_path = tmp_path / "crash-after-commit.sqlite"
    script = """
import os, sys
from imia.eire_omega import Event, Severity, SQLiteEventStore
store = SQLiteEventStore(sys.argv[1])
store.append(Event(event_id="durable", event_type="crash_test",
    severity=Severity.RECOVERABLE, source_id="subprocess",
    scope=("artifact",), idempotency_key="durable-key"))
os._exit(0)
"""
    env = dict(os.environ)
    src = str(Path(__file__).parents[1] / "src")
    env["PYTHONPATH"] = src + os.pathsep + env.get("PYTHONPATH", "")
    completed = subprocess.run([sys.executable, "-c", script, str(db_path)], env=env, check=False)
    assert completed.returncode == 0
    recovered = SQLiteEventStore(db_path)
    rows = recovered.replay()
    assert len(rows) == 1
    assert rows[0]["event"]["event_id"] == "durable"


def test_uncommitted_transaction_is_rolled_back_after_process_exit(tmp_path):
    db_path = tmp_path / "crash-mid-transaction.sqlite"
    store = SQLiteEventStore(db_path)
    script = """
import os, sqlite3, sys
db = sqlite3.connect(sys.argv[1])
db.execute("BEGIN IMMEDIATE")
db.execute("INSERT INTO event_journal(event_id,idempotency_key,payload,recorded_at) VALUES(?,?,?,?)",
           ("partial", "partial-key", "{}", "2026-12-26T00:00:00+00:00"))
os._exit(0)
"""
    completed = subprocess.run([sys.executable, "-c", script, str(db_path)], check=False)
    assert completed.returncode == 0
    recovered = SQLiteEventStore(db_path)
    assert recovered.replay() == []
    assert recovered.head_sequence() == 0


def test_checkpoint_payload_tampering_is_detected(tmp_path):
    db_path = tmp_path / "tampered-checkpoint.sqlite"
    store = SQLiteEventStore(db_path)
    saved = store.save_checkpoint("checkpoint-1", {"cursor": 9, "state": "good"})
    import sqlite3
    with sqlite3.connect(db_path) as db:
        db.execute("UPDATE checkpoints SET payload=? WHERE checkpoint_ref=?",
                   ('{"cursor":10,"state":"tampered"}', "checkpoint-1"))
    with pytest.raises(ValueError, match="integrity verification failed"):
        store.load_checkpoint("checkpoint-1", saved["digest"])


def test_replay_is_stable_across_reopen_and_repeated_reads(tmp_path):
    db_path = tmp_path / "replay.sqlite"
    first = SQLiteEventStore(db_path)
    first.append(event("one", "key-one"))
    first.append(event("two", "key-two"))
    expected = first.replay()
    reopened = SQLiteEventStore(db_path)
    assert reopened.replay() == expected
    assert reopened.replay() == expected
