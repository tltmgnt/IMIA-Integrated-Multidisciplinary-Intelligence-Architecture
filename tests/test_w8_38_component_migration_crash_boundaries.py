"""Additional W8.38 crash injection at component checkpoint and migration boundaries."""

import json
import sqlite3

import pytest

from imia.open_ended_research_orchestrator import OpenEndedResearchOrchestrator
from imia.research_event_store import (
    ResearchEventIntegrityError, ResearchEventStore, canonical_json,
)
from imia.research_scheduler import AdaptiveResearchScheduler, ResearchTaskSpec
from imia.research_session_recovery import (
    CHECKPOINT_SCHEMA, LEGACY_CHECKPOINT_SCHEMA, ResearchSessionRecovery, _digest,
)


def _engine(database, session_id):
    store = ResearchEventStore(database)
    engine = OpenEndedResearchOrchestrator({}, event_store=store)
    engine.create_session(session_id, ["Q1"])
    return store, engine


def _checkpoint_rows(database, session_id):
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


def test_scheduler_component_checkpoint_failure_rolls_back_entire_bundle(tmp_path):
    database = tmp_path / "component-checkpoint.sqlite3"
    store, engine = _engine(database, "component-checkpoint")
    scheduler = AdaptiveResearchScheduler()
    recovery = ResearchSessionRecovery(store)
    recovery.checkpoint(engine, "component-checkpoint", scheduler=scheduler)
    before = _checkpoint_rows(database, "component-checkpoint")

    scheduler.submit_many([
        ResearchTaskSpec(
            task_id="new-task", question_id="Q1", priority=0.8,
            estimated_cost=1.0, max_attempts=2,
        )
    ])
    with sqlite3.connect(database) as connection:
        connection.execute(
            """CREATE TRIGGER reject_scheduler_checkpoint
               BEFORE UPDATE ON research_scheduler_checkpoints
               BEGIN SELECT RAISE(ABORT, 'injected component checkpoint failure'); END"""
        )

    with pytest.raises(sqlite3.IntegrityError, match="injected component checkpoint failure"):
        recovery.checkpoint(engine, "component-checkpoint", scheduler=scheduler)

    after = _checkpoint_rows(database, "component-checkpoint")
    assert after == before
    # The live scheduler can contain the uncommitted candidate; durable state remains
    # the prior coherent bundle and must be re-checkpointed after the fault is removed.
    with sqlite3.connect(database) as connection:
        connection.execute("DROP TRIGGER reject_scheduler_checkpoint")
    recovery.checkpoint(engine, "component-checkpoint", scheduler=scheduler)
    committed = _checkpoint_rows(database, "component-checkpoint")
    assert committed[0] is not None and committed[1] is not None
    assert json.loads(committed[1][3])["tasks"][0]["task_id"] == "new-task"


def _downgrade_to_v1(database, session_id):
    with sqlite3.connect(database) as connection:
        row = connection.execute(
            "SELECT payload_json FROM research_session_checkpoints WHERE session_id = ?",
            (session_id,),
        ).fetchone()
        payload = json.loads(row[0])
        payload.pop("orchestrator_config", None)
        connection.execute(
            """UPDATE research_session_checkpoints
               SET schema = ?, payload_json = ?, payload_digest = ?
               WHERE session_id = ?""",
            (LEGACY_CHECKPOINT_SCHEMA, canonical_json(payload), _digest(payload), session_id),
        )


def test_schema_migration_component_binding_failure_rolls_back_all_writes(tmp_path):
    database = tmp_path / "migration-component-failure.sqlite3"
    store, engine = _engine(database, "migration-component")
    scheduler = AdaptiveResearchScheduler()
    recovery = ResearchSessionRecovery(store)
    recovery.checkpoint(engine, "migration-component", scheduler=scheduler)
    _downgrade_to_v1(database, "migration-component")
    before = _checkpoint_rows(database, "migration-component")
    before_events = store.read_events("migration-component")

    with sqlite3.connect(database) as connection:
        connection.execute(
            """CREATE TRIGGER reject_migration_component_binding
               BEFORE UPDATE ON research_scheduler_checkpoints
               BEGIN SELECT RAISE(ABORT, 'injected migration component failure'); END"""
        )

    fresh = OpenEndedResearchOrchestrator(
        {}, event_store=ResearchEventStore(database),
    )
    with pytest.raises(sqlite3.IntegrityError, match="injected migration component failure"):
        ResearchSessionRecovery(fresh.event_store).migrate_legacy_checkpoint(
            fresh, "migration-component", actor="operator",
            reason="inject component binding crash boundary",
        )

    assert fresh.event_store.read_events("migration-component") == before_events
    assert _checkpoint_rows(database, "migration-component") == before
    with sqlite3.connect(database) as connection:
        schema = connection.execute(
            "SELECT schema FROM research_session_checkpoints WHERE session_id = ?",
            ("migration-component",),
        ).fetchone()[0]
        connection.execute("DROP TRIGGER reject_migration_component_binding")
    assert schema == LEGACY_CHECKPOINT_SCHEMA
    assert schema != CHECKPOINT_SCHEMA
    # Retrying after the injected fault is removed completes the migration once.
    result = ResearchSessionRecovery(fresh.event_store).migrate_legacy_checkpoint(
        fresh, "migration-component", actor="operator",
        reason="retry after transient storage fault",
    )
    assert result["migrated"] is True
    assert fresh.event_store.read_events("migration-component")[-1]["event_type"] == (
        "CHECKPOINT_SCHEMA_MIGRATED"
    )
