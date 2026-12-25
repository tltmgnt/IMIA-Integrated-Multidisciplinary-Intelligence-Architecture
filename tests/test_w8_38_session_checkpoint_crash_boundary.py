"""W8.38 regression for the session-checkpoint transaction boundary."""

import sqlite3

import pytest

from imia.open_ended_research_orchestrator import OpenEndedResearchOrchestrator
from imia.research_event_store import ResearchEventStore
from imia.research_scheduler import AdaptiveResearchScheduler
from imia.research_session_recovery import ResearchSessionRecovery


def _durable_snapshot(database, session_id):
    with sqlite3.connect(database) as connection:
        session = connection.execute(
            """SELECT schema, event_count, head_digest, payload_json, payload_digest
               FROM research_session_checkpoints WHERE session_id = ?""",
            (session_id,),
        ).fetchone()
        scheduler = connection.execute(
            """SELECT schema, event_count, head_digest, snapshot_json, snapshot_digest
               FROM research_scheduler_checkpoints WHERE session_id = ?""",
            (session_id,),
        ).fetchone()
        head = connection.execute(
            "SELECT event_count, head_digest FROM session_heads WHERE session_id = ?",
            (session_id,),
        ).fetchone()
        events = connection.execute(
            "SELECT COUNT(*) FROM research_events WHERE session_id = ?",
            (session_id,),
        ).fetchone()[0]
    return session, scheduler, head, events


def test_session_component_checkpoint_failure_rolls_back_entire_bundle(tmp_path):
    database = tmp_path / "session-component-checkpoint.sqlite3"
    store = ResearchEventStore(database)
    engine = OpenEndedResearchOrchestrator({}, event_store=store)
    engine.create_session("session-component-checkpoint", ["Q1"])
    scheduler = AdaptiveResearchScheduler()
    recovery = ResearchSessionRecovery(store)
    recovery.checkpoint(
        engine, "session-component-checkpoint", scheduler=scheduler,
    )
    before = _durable_snapshot(database, "session-component-checkpoint")

    # Change live session state so the retry must publish a distinct checkpoint.
    engine.sessions["session-component-checkpoint"].queue.append("Q2")
    with sqlite3.connect(database) as connection:
        connection.execute(
            """CREATE TRIGGER reject_session_checkpoint
               BEFORE UPDATE ON research_session_checkpoints
               BEGIN SELECT RAISE(ABORT, 'injected session checkpoint failure'); END"""
        )

    with pytest.raises(sqlite3.IntegrityError, match="injected session checkpoint failure"):
        recovery.checkpoint(
            engine, "session-component-checkpoint", scheduler=scheduler,
        )

    assert _durable_snapshot(database, "session-component-checkpoint") == before

    with sqlite3.connect(database) as connection:
        connection.execute("DROP TRIGGER reject_session_checkpoint")

    recovery.checkpoint(
        engine, "session-component-checkpoint", scheduler=scheduler,
    )
    after = _durable_snapshot(database, "session-component-checkpoint")
    assert after != before
    assert after[0] is not None and after[1] is not None
