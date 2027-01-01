import hashlib
import json
import sqlite3
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import pytest

from imia.durable_evidence_ledger import (
    GENESIS_HASH,
    ConcurrentLedgerUpdate,
    DurableEvidenceLedger,
    LedgerIntegrityError,
)


def test_append_and_reconstruct_revision_across_reopen(tmp_path):
    path = tmp_path / "ledger.sqlite"
    ledger = DurableEvidenceLedger(path)
    event = ledger.create_revision(
        "claim:N1", "r1", None, {"evidence": ["e1"], "status": "fresh"},
        "auditor", "Initial reviewed snapshot",
    )
    checkpoint = event["event_hash"]

    reopened = DurableEvidenceLedger(path)
    rebuilt = reopened.reconstruct("claim:N1")
    assert rebuilt["head"]["event_hash"] == checkpoint
    assert rebuilt["revisions"]["r1"]["evidence_snapshot"] == {
        "evidence": ["e1"], "status": "fresh"
    }


def test_revision_requires_existing_parent_and_unique_id(tmp_path):
    ledger = DurableEvidenceLedger(tmp_path / "ledger.sqlite")
    with pytest.raises(ValueError, match="parent revision"):
        ledger.create_revision("N1", "r2", "missing", {}, "actor", "reason")
    ledger.create_revision("N1", "r1", None, {}, "actor", "reason")
    with pytest.raises(ValueError, match="already exists"):
        ledger.create_revision("N1", "r1", None, {}, "actor", "reason")


def test_batch_append_rolls_back_all_events_on_storage_failure(tmp_path):
    path = tmp_path / "ledger.sqlite"
    ledger = DurableEvidenceLedger(path)
    with sqlite3.connect(path) as connection:
        connection.execute(
            """CREATE TRIGGER reject_second BEFORE INSERT ON ledger_events
               WHEN NEW.event_type = 'SECOND'
               BEGIN SELECT RAISE(ABORT, 'simulated storage failure'); END"""
        )
    with pytest.raises(sqlite3.IntegrityError, match="simulated storage failure"):
        ledger.append_events("N1", [
            ("FIRST", {"ok": True}),
            ("SECOND", {"ok": True}),
        ])
    assert ledger.head("N1") == {"sequence": 0, "event_hash": GENESIS_HASH}
    assert ledger.reconstruct("N1")["events"] == []


def test_expected_checkpoint_prevents_stale_concurrent_append(tmp_path):
    ledger = DurableEvidenceLedger(tmp_path / "ledger.sqlite")
    first = ledger.append_event("N1", "EVIDENCE_ADDED", {"id": "e1"})
    checkpoint = first["event_hash"]
    ledger.append_event("N1", "EVIDENCE_INVALIDATED", {"id": "e1"})
    with pytest.raises(ConcurrentLedgerUpdate, match="expected checkpoint"):
        ledger.append_event(
            "N1", "REVISION_CREATED", {"id": "r1"}, expected_head_hash=checkpoint
        )
    assert ledger.head("N1")["sequence"] == 2


def test_hash_chain_detects_payload_tampering(tmp_path):
    path = tmp_path / "ledger.sqlite"
    ledger = DurableEvidenceLedger(path)
    ledger.append_event("N1", "EVIDENCE_ADDED", {"id": "e1"})
    with sqlite3.connect(path) as connection:
        connection.execute(
            "UPDATE ledger_events SET payload_json = ? WHERE stream_id = ? AND sequence = 1",
            ('{"id":"forged"}', "N1"),
        )
    with pytest.raises(LedgerIntegrityError, match="hash mismatch"):
        ledger.verify("N1")


def test_external_checkpoint_detects_consistent_history_rollback(tmp_path):
    path = tmp_path / "ledger.sqlite"
    ledger = DurableEvidenceLedger(path)
    first = ledger.append_event("N1", "EVIDENCE_ADDED", {"id": "e1"})
    external_anchor = first["event_hash"]
    ledger.append_event("N1", "EVIDENCE_INVALIDATED", {"id": "e1"})
    with pytest.raises(LedgerIntegrityError, match="externally retained checkpoint"):
        ledger.verify("N1", expected_head_hash=external_anchor)


def test_revision_snapshot_hash_is_rechecked_during_reconstruction(tmp_path):
    path = tmp_path / "ledger.sqlite"
    ledger = DurableEvidenceLedger(path)
    event = ledger.create_revision("N1", "r1", None, {"evidence": ["e1"]},
                                   "auditor", "Snapshot frozen")
    payload = dict(event["payload"])
    payload["evidence_snapshot"] = {"evidence": ["substituted"]}
    # Rebuild a valid event chain around a semantically forged snapshot. The
    # revision-level digest must still reject the altered snapshot.
    with sqlite3.connect(path) as connection:
        connection.execute(
            "UPDATE ledger_events SET payload_json = ? WHERE stream_id = ? AND sequence = 1",
            (json.dumps(payload, sort_keys=True, separators=(",", ":")), "N1"),
        )
        body = {
            "stream_id": "N1", "sequence": 1, "event_type": "REVISION_CREATED",
            "payload": payload, "previous_hash": GENESIS_HASH,
        }
        digest = hashlib.sha256(json.dumps(
            body, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
            allow_nan=False,
        ).encode("utf-8")).hexdigest()
        connection.execute(
            "UPDATE ledger_events SET event_hash = ? WHERE stream_id = ? AND sequence = 1",
            (digest, "N1"),
        )
        connection.execute(
            "UPDATE ledger_heads SET event_hash = ? WHERE stream_id = ?", (digest, "N1")
        )
    with pytest.raises(LedgerIntegrityError, match="snapshot hash mismatch"):
        ledger.reconstruct("N1")


def test_concurrent_revision_writers_cannot_create_duplicate_ids(tmp_path):
    path = tmp_path / "ledger.sqlite"
    ledger_a = DurableEvidenceLedger(path)
    ledger_b = DurableEvidenceLedger(path)
    barrier = Barrier(2)

    def create(ledger):
        barrier.wait(timeout=5)
        try:
            return ledger.create_revision(
                "N1", "same-revision", None, {"evidence": ["e1"]},
                "actor", "concurrent create",
            )
        except ValueError as exc:
            return exc

    with ThreadPoolExecutor(max_workers=2) as pool:
        outcomes = list(pool.map(create, (ledger_a, ledger_b)))

    successes = [item for item in outcomes if isinstance(item, dict)]
    failures = [item for item in outcomes if isinstance(item, ValueError)]
    assert len(successes) == 1
    assert len(failures) == 1
    assert "already exists" in str(failures[0])
    rebuilt = ledger_a.reconstruct("N1")
    assert list(rebuilt["revisions"]) == ["same-revision"]
    assert rebuilt["head"]["sequence"] == 1
