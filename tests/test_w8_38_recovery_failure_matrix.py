"""W8.38 crash-boundary regression tests for SQLite and artifact storage."""

import sqlite3

import pytest

from imia.millennium_artifact_store import ingest_artifact_file, verify_stored_artifact
from imia.research_event_store import ResearchEventStore, event_digest


def _event(sequence, previous):
    event = {
        "sequence": sequence,
        "event_type": "TEST_EVENT",
        "payload": {"sequence": sequence},
        "previous_digest": previous,
    }
    event["event_digest"] = event_digest(event)
    return event


@pytest.mark.parametrize(
    "trigger_sql",
    [
        """CREATE TRIGGER fail_event_insert BEFORE INSERT ON research_events
           BEGIN SELECT RAISE(ABORT, 'injected event insert failure'); END""",
        """CREATE TRIGGER fail_head_update BEFORE UPDATE ON session_heads
           BEGIN SELECT RAISE(ABORT, 'injected head update failure'); END""",
    ],
)
def test_event_insert_and_head_update_failures_rollback_atomically(
    tmp_path, trigger_sql,
):
    database = tmp_path / "events.sqlite3"
    store = ResearchEventStore(database)
    with sqlite3.connect(database) as connection:
        connection.execute(trigger_sql)

    event = _event(0, "0" * 64)
    with pytest.raises(sqlite3.IntegrityError, match="injected"):
        store.append_event("crash-boundary", event)

    with sqlite3.connect(database) as connection:
        assert connection.execute(
            "SELECT COUNT(*) FROM research_events WHERE session_id = ?",
            ("crash-boundary",),
        ).fetchone()[0] == 0
        assert connection.execute(
            "SELECT COUNT(*) FROM session_heads WHERE session_id = ?",
            ("crash-boundary",),
        ).fetchone()[0] == 0

    with sqlite3.connect(database) as connection:
        connection.execute("DROP TRIGGER IF EXISTS fail_event_insert")
        connection.execute("DROP TRIGGER IF EXISTS fail_head_update")
    store.append_event("crash-boundary", event)
    assert store.read_events("crash-boundary") == [event]


def test_artifact_published_before_checkpoint_reference_is_a_safe_orphan(tmp_path):
    source = tmp_path / "source.txt"
    source.write_text("immutable payload\n", encoding="utf-8")
    artifact_root = tmp_path / "objects"
    manifest = ingest_artifact_file(
        source, artifact_root, artifact_id="orphan-fixture",
        kind="test-evidence", source_url="https://example.org/evidence",
        source_revision="commit:0123456789abcdef", media_type="text/plain",
    )
    object_path = artifact_root / "sha256" / manifest["sha256"][:2] / manifest["sha256"]
    assert object_path.is_file()
    assert verify_stored_artifact(
        {key: value for key, value in manifest.items() if key != "storage_path"},
        store_dir=artifact_root,
    )["valid"] is True
    # No session/checkpoint references this object; it is not auto-ingested evidence.
    store = ResearchEventStore(tmp_path / "orphan.sqlite3")
    assert store.list_sessions() == []


def test_missing_referenced_artifact_fails_closed(tmp_path):
    source = tmp_path / "source.txt"
    source.write_text("required payload\n", encoding="utf-8")
    artifact_root = tmp_path / "objects"
    manifest = ingest_artifact_file(
        source, artifact_root, artifact_id="missing-fixture",
        kind="test-evidence", source_url="https://example.org/evidence",
        source_revision="commit:fedcba9876543210", media_type="text/plain",
    )
    object_path = artifact_root / "sha256" / manifest["sha256"][:2] / manifest["sha256"]
    object_path.unlink()
    with pytest.raises(FileNotFoundError, match="missing"):
        verify_stored_artifact(
            {key: value for key, value in manifest.items() if key != "storage_path"},
            store_dir=artifact_root,
        )
