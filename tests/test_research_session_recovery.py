import json
import sqlite3

import pytest

from imia.approval_registry import ApprovalRegistry, approval_request_digest
from imia.millennium_artifact_store import ingest_artifact_file
from imia.open_ended_research_orchestrator import OpenEndedResearchOrchestrator
from imia.open_research_policy import OpenResearchPolicy
from imia.research_learning import ResearchLearningLedger
from imia.research_event_store import (
    ResearchEventIntegrityError, ResearchEventStore, canonical_json,
)
from imia.research_session_recovery import (
    CHECKPOINT_SCHEMA, LEGACY_CHECKPOINT_SCHEMA, ResearchSessionRecovery, _digest,
    _validate_learning_approval_bindings,
)


def test_fresh_process_restore_is_inert_and_resumes_queued_work(tmp_path):
    database = tmp_path / "research.sqlite3"
    event_store = ResearchEventStore(database)
    calls = []
    first = OpenEndedResearchOrchestrator(
        {"EXPLORE": lambda context: calls.append(context["question"]) or {"ok": True}},
        event_store=event_store,
        total_budget=12,
    )
    first.create_session("recover-me", ["Q1"])
    first.sessions["recover-me"].queue.append({"question": "Q2", "origin": "FOLLOW_UP"})
    first.sessions["recover-me"].state = "PAUSED"
    checkpoint = ResearchSessionRecovery(event_store).checkpoint(first, "recover-me")

    restored_calls = []
    second = OpenEndedResearchOrchestrator(
        {"EXPLORE": lambda context: restored_calls.append(context["question"]) or {}},
        event_store=ResearchEventStore(database),
        total_budget=12,
    )
    recovery = ResearchSessionRecovery(second.event_store)
    restored = recovery.restore(second, "recover-me")

    assert restored["restored"] is True
    assert restored["state"] == "PAUSED"
    assert [item["question"] for item in restored["queued_questions"]] == ["Q1", "Q2"]
    assert restored["adapters_dispatched"] is False
    assert restored["external_effects_replayed"] is False
    assert restored["learning_ledger_restored"] is False
    assert restored["approval_registry_restored"] is False
    assert restored["scheduler_restored"] is False
    assert restored_calls == []
    assert checkpoint["head_digest"] != "0" * 64
    assert second.audit_is_valid("recover-me")
    resumed = second.run("recover-me", max_cycles=1)
    assert resumed["processed_questions"] == ["Q1"]
    assert restored_calls == ["Q1"]


def test_interrupted_running_session_restores_as_paused(tmp_path):
    store = ResearchEventStore(tmp_path / "interrupted.sqlite3")
    first = OpenEndedResearchOrchestrator({}, event_store=store)
    first.create_session("interrupted", ["Q"])
    first.sessions["interrupted"].state = "RUNNING"
    recovery = ResearchSessionRecovery(store)
    recovery.checkpoint(first, "interrupted")

    second = OpenEndedResearchOrchestrator({}, event_store=ResearchEventStore(store.database))
    result = ResearchSessionRecovery(second.event_store).restore(second, "interrupted")
    assert result["state"] == "PAUSED"
    recovered_event = second.sessions["interrupted"].events[-1]
    assert recovered_event["event_type"] == "SESSION_RECOVERED_INERT"
    assert recovered_event["payload"]["interrupted_state"] == "RUNNING"
    assert recovered_event["payload"]["adapters_dispatched"] is False


def test_stale_checkpoint_fails_closed_when_event_chain_advances(tmp_path):
    store = ResearchEventStore(tmp_path / "stale.sqlite3")
    first = OpenEndedResearchOrchestrator({}, event_store=store)
    first.create_session("stale", ["Q"])
    recovery = ResearchSessionRecovery(store)
    recovery.checkpoint(first, "stale")
    first._record(first.sessions["stale"], "LATER_EVENT", {"value": 1})

    second = OpenEndedResearchOrchestrator({}, event_store=ResearchEventStore(store.database))
    with pytest.raises(ResearchEventIntegrityError, match="stale"):
        ResearchSessionRecovery(second.event_store).restore(second, "stale")
    assert "stale" not in second.sessions


def test_checkpoint_payload_tampering_is_rejected(tmp_path):
    database = tmp_path / "tampered.sqlite3"
    store = ResearchEventStore(database)
    first = OpenEndedResearchOrchestrator({}, event_store=store)
    first.create_session("tampered", ["Q"])
    ResearchSessionRecovery(store).checkpoint(first, "tampered")
    with sqlite3.connect(database) as connection:
        connection.execute(
            "UPDATE research_session_checkpoints SET payload_json = ? WHERE session_id = ?",
            ('{"session_id":"tampered"}', "tampered"),
        )

    second = OpenEndedResearchOrchestrator({}, event_store=ResearchEventStore(database))
    with pytest.raises(ResearchEventIntegrityError, match="fields"):
        ResearchSessionRecovery(second.event_store).restore(second, "tampered")
    assert "tampered" not in second.sessions


@pytest.mark.parametrize("mutation", ["over_budget", "unreconciled"])
def test_restore_rejects_inconsistent_budget_counters(tmp_path, mutation):
    database = tmp_path / f"budget-{mutation}.sqlite3"
    store = ResearchEventStore(database)
    first = OpenEndedResearchOrchestrator(
        {}, event_store=store, total_budget=5.0,
    )
    first.create_session(f"budget-{mutation}", ["Q"])
    recovery = ResearchSessionRecovery(store)
    recovery.checkpoint(first, f"budget-{mutation}")

    with sqlite3.connect(database) as connection:
        row = connection.execute(
            "SELECT payload_json FROM research_session_checkpoints WHERE session_id = ?",
            (f"budget-{mutation}",),
        ).fetchone()
        payload = json.loads(row[0])
        if mutation == "over_budget":
            payload["spent"] = 6.0
            payload["remaining"] = 0.0
        else:
            payload["spent"] = 1.0
            payload["remaining"] = 5.0
        connection.execute(
            """UPDATE research_session_checkpoints
               SET payload_json = ?, payload_digest = ? WHERE session_id = ?""",
            (canonical_json(payload), _digest(payload), f"budget-{mutation}"),
        )

    second = OpenEndedResearchOrchestrator(
        {}, event_store=ResearchEventStore(database), total_budget=5.0,
    )
    with pytest.raises(ResearchEventIntegrityError, match="budget counters"):
        ResearchSessionRecovery(second.event_store).restore(
            second, f"budget-{mutation}",
        )
    assert f"budget-{mutation}" not in second.sessions


def test_restore_rejects_missing_checkpoint_and_duplicate_live_session(tmp_path):
    store = ResearchEventStore(tmp_path / "missing.sqlite3")
    engine = OpenEndedResearchOrchestrator({}, event_store=store)
    recovery = ResearchSessionRecovery(store)
    with pytest.raises(KeyError, match="no checkpoint"):
        recovery.restore(engine, "missing")
    engine.create_session("live", ["Q"])
    recovery.checkpoint(engine, "live")
    with pytest.raises(ValueError, match="already exists"):
        recovery.restore(engine, "live")


def test_checkpoint_rejects_event_chain_advance_before_commit(tmp_path, monkeypatch):
    from imia.research_scheduler import AdaptiveResearchScheduler

    database = tmp_path / "checkpoint-race.sqlite3"
    store = ResearchEventStore(database)
    engine = OpenEndedResearchOrchestrator({}, event_store=store)
    session = engine.create_session("checkpoint-race", ["Q"])
    scheduler = AdaptiveResearchScheduler()
    original_snapshot = scheduler.snapshot

    def advance_event_chain_during_snapshot():
        engine._record(session, "CONCURRENT_EVENT", {"source": "race-test"})
        return original_snapshot()

    monkeypatch.setattr(scheduler, "snapshot", advance_event_chain_during_snapshot)
    recovery = ResearchSessionRecovery(store)
    with pytest.raises(ResearchEventIntegrityError, match="head changed during checkpoint"):
        recovery.checkpoint(
            engine, "checkpoint-race", scheduler=scheduler,
        )

    assert store.read_events("checkpoint-race")[-1]["event_type"] == "CONCURRENT_EVENT"
    with sqlite3.connect(database) as connection:
        checkpoint_count = connection.execute(
            "SELECT COUNT(*) FROM research_session_checkpoints WHERE session_id = ?",
            ("checkpoint-race",),
        ).fetchone()[0]
    assert checkpoint_count == 0


def test_durable_authorized_start_restores_as_interrupted_on_next_process(tmp_path):
    from imia.research_scheduler import AdaptiveResearchScheduler, ResearchTaskSpec

    database = tmp_path / "volatile-start.sqlite3"
    store = ResearchEventStore(database)
    first = OpenEndedResearchOrchestrator({}, event_store=store)
    first.create_session("volatile-start", ["Q"])
    scheduler = AdaptiveResearchScheduler()
    scheduler.submit_many([
        ResearchTaskSpec(
            task_id="volatile-task",
            question_id="Q",
            priority=0.9,
            estimated_cost=1.0,
            max_attempts=3,
        )
    ])
    scheduler.schedule(available_budget=2.0)
    recovery = ResearchSessionRecovery(store)
    recovery.checkpoint(first, "volatile-start", scheduler=scheduler)

    # First process restores inertly, then the host explicitly reconciles and
    # starts the reserved task. This start is intentionally not checkpointed.
    second = OpenEndedResearchOrchestrator(
        {}, event_store=ResearchEventStore(database),
    )
    second_recovery = ResearchSessionRecovery(second.event_store)
    restored = second_recovery.restore(second, "volatile-start")
    bundle = restored["recovery_bundle"]
    resumed = bundle.authorize_interrupted_task_resume(
        "volatile-task",
        actual_cost=0.0,
        reason="host confirmed prior attempt did not execute",
        available_budget=2.0,
        policy_authorizer=lambda context: True,
        approval_validator=lambda context: True,
    )
    assert resumed["task_reserved"] is True
    started = bundle.authorize_reserved_task_start(
        "volatile-task",
        policy_authorizer=lambda context: True,
        approval_validator=lambda context: True,
    )
    assert started["task"]["status"] == "RUNNING"

    # The authorized start and its audit/checkpoint bindings are durable.
    # Restore retains RUNNING but requires explicit reconciliation; it never
    # silently resumes a worker or replays an external effect.
    third = OpenEndedResearchOrchestrator(
        {}, event_store=ResearchEventStore(database),
    )
    third_recovery = ResearchSessionRecovery(third.event_store)
    restored_again = third_recovery.restore(third, "volatile-start")
    task = restored_again["scheduler"].task_snapshot("volatile-task")
    assert task["status"] == "RUNNING"
    assert task["attempts"] == 1
    assert task["recovery_required"] is True
    assert restored_again["adapters_dispatched"] is False
    assert restored_again["external_effects_replayed"] is False


def _restored_scheduled_task(tmp_path, session_id):
    from imia.research_scheduler import AdaptiveResearchScheduler, ResearchTaskSpec

    database = tmp_path / f"{session_id}.sqlite3"
    store = ResearchEventStore(database)
    first = OpenEndedResearchOrchestrator({}, event_store=store)
    first.create_session(session_id, ["Q"])
    scheduler = AdaptiveResearchScheduler()
    scheduler.submit_many([
        ResearchTaskSpec(
            task_id="task",
            question_id="Q",
            priority=0.8,
            estimated_cost=1.0,
            max_attempts=2,
        )
    ])
    scheduler.schedule(available_budget=2.0)
    ResearchSessionRecovery(store).checkpoint(
        first, session_id, scheduler=scheduler,
    )
    second = OpenEndedResearchOrchestrator(
        {}, event_store=ResearchEventStore(database),
    )
    restored = ResearchSessionRecovery(second.event_store).restore(second, session_id)
    bundle = restored["recovery_bundle"]
    bundle.authorize_interrupted_task_resume(
        "task",
        actual_cost=0.0,
        reason="host reconciled interrupted attempt",
        available_budget=2.0,
        policy_authorizer=lambda context: True,
        approval_validator=lambda context: True,
    )
    return database, second, bundle


def test_authorized_task_start_commits_scheduler_event_and_checkpoints_atomically(
    tmp_path,
):
    database, orchestrator, bundle = _restored_scheduled_task(tmp_path, "durable-start")
    started = bundle.authorize_reserved_task_start(
        "task",
        policy_authorizer=lambda context: True,
        approval_validator=lambda context: True,
    )
    assert started["task"]["status"] == "RUNNING"
    assert started["task"]["attempts"] == 1
    assert started["adapter_dispatched"] is False
    assert started["external_effect_started"] is False

    events = orchestrator.event_store.read_events("durable-start")
    assert events[-1]["event_type"] == "TASK_START_AUTHORIZED"
    assert events[-1]["payload"]["task_id"] == "task"
    assert events[-1]["payload"]["adapter_dispatched"] is False

    third = OpenEndedResearchOrchestrator(
        {}, event_store=ResearchEventStore(database),
    )
    restored = ResearchSessionRecovery(third.event_store).restore(
        third, "durable-start",
    )
    task = restored["scheduler"].task_snapshot("task")
    assert task["status"] == "RUNNING"
    assert task["attempts"] == 1
    assert task["recovery_required"] is True
    assert restored["adapters_dispatched"] is False
    assert restored["external_effects_replayed"] is False


def test_authorized_task_start_database_failure_leaves_live_and_durable_state_unchanged(
    tmp_path,
):
    database, orchestrator, bundle = _restored_scheduled_task(
        tmp_path, "failed-durable-start",
    )
    before_events = orchestrator.event_store.read_events("failed-durable-start")
    before_scheduler = bundle.scheduler.snapshot()
    with sqlite3.connect(database) as connection:
        connection.execute(
            """CREATE TRIGGER reject_task_start BEFORE INSERT ON research_events
               WHEN NEW.event_json LIKE '%TASK_START_AUTHORIZED%'
               BEGIN SELECT RAISE(ABORT, 'injected task-start failure'); END"""
        )

    with pytest.raises(sqlite3.IntegrityError, match="injected task-start failure"):
        bundle.authorize_reserved_task_start(
            "task",
            policy_authorizer=lambda context: True,
            approval_validator=lambda context: True,
        )

    assert bundle.scheduler.snapshot() == before_scheduler
    assert orchestrator.event_store.read_events("failed-durable-start") == before_events
    assert bundle.scheduler.task_snapshot("task")["status"] == "SCHEDULED"
    with sqlite3.connect(database) as connection:
        row = connection.execute(
            """SELECT event_count, head_digest FROM research_scheduler_checkpoints
               WHERE session_id = ?""",
            ("failed-durable-start",),
        ).fetchone()
    assert row == (len(before_events), before_events[-1]["event_digest"])



@pytest.mark.parametrize(
    "runtime_kwargs",
    [
        {"total_budget": 99.0},
        {"max_questions": 7},
        {
            "policy": OpenResearchPolicy(
                max_estimated_cost=100.0,
                require_approval_for_external_effects=False,
            )
        },
    ],
)
def test_restore_rejects_runtime_orchestrator_configuration_drift(
    tmp_path, runtime_kwargs,
):
    database = tmp_path / "orchestrator-config.sqlite3"
    store = ResearchEventStore(database)
    first = OpenEndedResearchOrchestrator(
        {}, event_store=store, total_budget=100.0, max_questions=25,
    )
    first.create_session("config-bound", ["Q"])
    ResearchSessionRecovery(store).checkpoint(first, "config-bound")

    runtime = {
        "total_budget": 100.0,
        "max_questions": 25,
    }
    runtime.update(runtime_kwargs)
    second = OpenEndedResearchOrchestrator(
        {}, event_store=ResearchEventStore(database), **runtime,
    )
    with pytest.raises(
        ResearchEventIntegrityError,
        match="runtime orchestrator budget, limits, or policy differ",
    ):
        ResearchSessionRecovery(second.event_store).restore(second, "config-bound")
    assert "config-bound" not in second.sessions


def test_checkpoint_records_orchestrator_configuration(tmp_path):
    store = ResearchEventStore(tmp_path / "orchestrator-config-recorded.sqlite3")
    engine = OpenEndedResearchOrchestrator(
        {}, event_store=store, total_budget=17.5, max_questions=9,
        policy=OpenResearchPolicy(
            max_estimated_cost=12.0,
            require_approval_for_external_effects=True,
            require_approval_for_sensitive_actions=False,
        ),
    )
    engine.create_session("config-recorded", ["Q"])
    recovery = ResearchSessionRecovery(store)
    recovery.checkpoint(engine, "config-recorded")
    with sqlite3.connect(store.database) as connection:
        raw = connection.execute(
            "SELECT payload_json FROM research_session_checkpoints WHERE session_id=?",
            ("config-recorded",),
        ).fetchone()[0]
    payload = json.loads(raw)
    assert payload["orchestrator_config"] == {
        "total_budget": 17.5,
        "max_questions": 9,
        "policy": engine.policy.to_dict(),
    }



def _downgrade_checkpoint_to_legacy_v1(database, session_id, *, remove_config=True):
    with sqlite3.connect(database) as connection:
        row = connection.execute(
            """SELECT payload_json FROM research_session_checkpoints
               WHERE session_id = ?""",
            (session_id,),
        ).fetchone()
        payload = json.loads(row[0])
        if remove_config:
            payload.pop("orchestrator_config", None)
        connection.execute(
            """UPDATE research_session_checkpoints
               SET schema = ?, payload_json = ?, payload_digest = ?
               WHERE session_id = ?""",
            (LEGACY_CHECKPOINT_SCHEMA, canonical_json(payload), _digest(payload), session_id),
        )


def test_explicit_v1_migration_binds_host_config_and_restores_inertly(tmp_path):
    database = tmp_path / "legacy-v1.sqlite3"
    first_store = ResearchEventStore(database)
    first = OpenEndedResearchOrchestrator(
        {}, event_store=first_store, total_budget=23.0, max_questions=11,
    )
    first.create_session("legacy-session", ["Q1"])
    recovery = ResearchSessionRecovery(first_store)
    recovery.checkpoint(first, "legacy-session")
    _downgrade_checkpoint_to_legacy_v1(database, "legacy-session")

    runtime = OpenEndedResearchOrchestrator(
        {}, event_store=ResearchEventStore(database),
        total_budget=23.0, max_questions=11,
    )
    runtime_recovery = ResearchSessionRecovery(runtime.event_store)
    migrated = runtime_recovery.migrate_legacy_checkpoint(
        runtime, "legacy-session", actor="operator-1",
        reason="approved compatibility migration",
    )
    assert migrated["migrated"] is True
    assert migrated["schema"] == CHECKPOINT_SCHEMA
    events = runtime.event_store.read_events("legacy-session")
    assert events[-1]["event_type"] == "CHECKPOINT_SCHEMA_MIGRATED"
    assert events[-1]["payload"]["actor"] == "operator-1"
    assert events[-1]["payload"]["adapters_dispatched"] is False

    repeated = runtime_recovery.migrate_legacy_checkpoint(
        runtime, "legacy-session", actor="operator-1",
        reason="repeat request",
    )
    assert repeated["already_migrated"] is True
    assert len(runtime.event_store.read_events("legacy-session")) == len(events)

    restored_engine = OpenEndedResearchOrchestrator(
        {}, event_store=ResearchEventStore(database),
        total_budget=23.0, max_questions=11,
    )
    restored = ResearchSessionRecovery(restored_engine.event_store).restore(
        restored_engine, "legacy-session",
    )
    assert restored["restored"] is True
    assert restored["state"] == "CREATED"
    assert restored["adapters_dispatched"] is False
    assert restored["external_effects_replayed"] is False


def test_legacy_migration_rejects_runtime_policy_drift_without_mutation(tmp_path):
    database = tmp_path / "legacy-drift.sqlite3"
    store = ResearchEventStore(database)
    first = OpenEndedResearchOrchestrator(
        {}, event_store=store, total_budget=20.0, max_questions=8,
    )
    first.create_session("legacy-drift", ["Q"])
    ResearchSessionRecovery(store).checkpoint(first, "legacy-drift")
    _downgrade_checkpoint_to_legacy_v1(
        database, "legacy-drift", remove_config=False,
    )

    changed_runtime = OpenEndedResearchOrchestrator(
        {}, event_store=ResearchEventStore(database),
        total_budget=21.0, max_questions=8,
    )
    before = changed_runtime.event_store.read_events("legacy-drift")
    with pytest.raises(ResearchEventIntegrityError, match="runtime orchestrator"):
        ResearchSessionRecovery(changed_runtime.event_store).migrate_legacy_checkpoint(
            changed_runtime, "legacy-drift", actor="operator",
            reason="must not silently rebind",
        )
    assert changed_runtime.event_store.read_events("legacy-drift") == before
    with sqlite3.connect(database) as connection:
        schema = connection.execute(
            "SELECT schema FROM research_session_checkpoints WHERE session_id = ?",
            ("legacy-drift",),
        ).fetchone()[0]
    assert schema == LEGACY_CHECKPOINT_SCHEMA


@pytest.mark.parametrize(("actor", "reason"), [("", "reason"), ("actor", ""), (None, "reason")])
def test_legacy_migration_requires_actor_and_reason(tmp_path, actor, reason):
    database = tmp_path / f"legacy-audit-{actor}-{reason}.sqlite3"
    store = ResearchEventStore(database)
    engine = OpenEndedResearchOrchestrator({}, event_store=store)
    engine.create_session("legacy-audit", ["Q"])
    ResearchSessionRecovery(store).checkpoint(engine, "legacy-audit")
    _downgrade_checkpoint_to_legacy_v1(database, "legacy-audit")
    fresh = OpenEndedResearchOrchestrator(
        {}, event_store=ResearchEventStore(database),
    )
    with pytest.raises(ValueError, match="migration actor|migration reason"):
        ResearchSessionRecovery(fresh.event_store).migrate_legacy_checkpoint(
            fresh, "legacy-audit", actor=actor, reason=reason,
        )


def test_legacy_migration_rolls_back_if_component_checkpoint_is_stale(tmp_path):
    database = tmp_path / "legacy-component-stale.sqlite3"
    store = ResearchEventStore(database)
    engine = OpenEndedResearchOrchestrator({}, event_store=store)
    engine.create_session("legacy-component", ["Q"])
    from imia.research_scheduler import AdaptiveResearchScheduler
    ResearchSessionRecovery(store).checkpoint(
        engine, "legacy-component", scheduler=AdaptiveResearchScheduler(),
    )
    _downgrade_checkpoint_to_legacy_v1(database, "legacy-component")
    with sqlite3.connect(database) as connection:
        connection.execute(
            """UPDATE research_scheduler_checkpoints
               SET event_count = event_count + 1 WHERE session_id = ?""",
            ("legacy-component",),
        )
    fresh = OpenEndedResearchOrchestrator(
        {}, event_store=ResearchEventStore(database),
    )
    before = fresh.event_store.read_events("legacy-component")
    with pytest.raises(ResearchEventIntegrityError, match="scheduler_checkpoints checkpoint"):
        ResearchSessionRecovery(fresh.event_store).migrate_legacy_checkpoint(
            fresh, "legacy-component", actor="operator", reason="test stale component",
        )
    assert fresh.event_store.read_events("legacy-component") == before
    with sqlite3.connect(database) as connection:
        schema = connection.execute(
            "SELECT schema FROM research_session_checkpoints WHERE session_id = ?",
            ("legacy-component",),
        ).fetchone()[0]
    assert schema == LEGACY_CHECKPOINT_SCHEMA


def _ingest_recovery_test_artifact(tmp_path, *, content=b"verified evidence bytes"):
    source = tmp_path / "evidence.bin"
    source.write_bytes(content)
    manifest = ingest_artifact_file(
        source, tmp_path / "artifact-store",
        artifact_id="evidence-1", kind="dataset",
        source_url="https://example.org/datasets/evidence.bin",
        source_revision="commit:0123456789abcdef",
        media_type="application/octet-stream",
    )
    manifest.pop("storage_path")
    return manifest, tmp_path / "artifact-store"


def test_checkpoint_and_fresh_restore_reconcile_content_addressed_artifacts(tmp_path):
    manifest, artifact_store = _ingest_recovery_test_artifact(tmp_path)
    database = tmp_path / "artifact-recovery.sqlite3"
    first_store = ResearchEventStore(database)
    first = OpenEndedResearchOrchestrator({}, event_store=first_store)
    first.create_session("artifact-session", ["Q"])
    checkpoint = ResearchSessionRecovery(first_store).checkpoint(
        first, "artifact-session",
        artifact_manifests=[manifest], artifact_store_dir=artifact_store,
    )
    assert checkpoint["checkpoint_digest"]

    second = OpenEndedResearchOrchestrator(
        {}, event_store=ResearchEventStore(database),
    )
    restored = ResearchSessionRecovery(second.event_store).restore(
        second, "artifact-session", artifact_store_dir=artifact_store,
    )
    assert restored["artifacts_reconciled"] == 1
    assert restored["artifact_manifests"] == [manifest]
    assert restored["adapters_dispatched"] is False
    assert restored["external_effects_replayed"] is False


def test_restore_rejects_missing_artifact_before_publishing_session(tmp_path):
    manifest, artifact_store = _ingest_recovery_test_artifact(tmp_path)
    database = tmp_path / "missing-artifact.sqlite3"
    store = ResearchEventStore(database)
    first = OpenEndedResearchOrchestrator({}, event_store=store)
    first.create_session("missing-artifact", ["Q"])
    ResearchSessionRecovery(store).checkpoint(
        first, "missing-artifact",
        artifact_manifests=[manifest], artifact_store_dir=artifact_store,
    )
    object_path = artifact_store / "sha256" / manifest["sha256"][:2] / manifest["sha256"]
    object_path.unlink()

    second = OpenEndedResearchOrchestrator(
        {}, event_store=ResearchEventStore(database),
    )
    with pytest.raises(ResearchEventIntegrityError, match="failed reconciliation"):
        ResearchSessionRecovery(second.event_store).restore(
            second, "missing-artifact", artifact_store_dir=artifact_store,
        )
    assert "missing-artifact" not in second.sessions


def test_restore_rejects_artifact_byte_tampering_before_publishing_session(tmp_path):
    manifest, artifact_store = _ingest_recovery_test_artifact(tmp_path)
    database = tmp_path / "tampered-artifact.sqlite3"
    store = ResearchEventStore(database)
    first = OpenEndedResearchOrchestrator({}, event_store=store)
    first.create_session("tampered-artifact", ["Q"])
    ResearchSessionRecovery(store).checkpoint(
        first, "tampered-artifact",
        artifact_manifests=[manifest], artifact_store_dir=artifact_store,
    )
    object_path = artifact_store / "sha256" / manifest["sha256"][:2] / manifest["sha256"]
    object_path.write_bytes(b"altered evidence bytes")

    second = OpenEndedResearchOrchestrator(
        {}, event_store=ResearchEventStore(database),
    )
    with pytest.raises(ResearchEventIntegrityError, match="digest or size mismatch"):
        ResearchSessionRecovery(second.event_store).restore(
            second, "tampered-artifact", artifact_store_dir=artifact_store,
        )
    assert "tampered-artifact" not in second.sessions


def test_restore_requires_artifact_store_for_nonempty_manifest(tmp_path):
    manifest, artifact_store = _ingest_recovery_test_artifact(tmp_path)
    database = tmp_path / "no-artifact-root.sqlite3"
    store = ResearchEventStore(database)
    first = OpenEndedResearchOrchestrator({}, event_store=store)
    first.create_session("no-artifact-root", ["Q"])
    ResearchSessionRecovery(store).checkpoint(
        first, "no-artifact-root",
        artifact_manifests=[manifest], artifact_store_dir=artifact_store,
    )
    second = OpenEndedResearchOrchestrator(
        {}, event_store=ResearchEventStore(database),
    )
    with pytest.raises(ResearchEventIntegrityError, match="store directory is required"):
        ResearchSessionRecovery(second.event_store).restore(second, "no-artifact-root")
    assert "no-artifact-root" not in second.sessions


@pytest.mark.parametrize("mutation", ["digest", "size", "uri"])
def test_checkpoint_rejects_invalid_artifact_manifest_before_persisting(tmp_path, mutation):
    manifest, artifact_store = _ingest_recovery_test_artifact(tmp_path)
    if mutation == "digest":
        manifest["sha256"] = "0" * 64
    elif mutation == "size":
        manifest["byte_count"] = True
    else:
        manifest["storage_uri"] = "sha256:" + "0" * 64
    store = ResearchEventStore(tmp_path / f"invalid-{mutation}.sqlite3")
    engine = OpenEndedResearchOrchestrator({}, event_store=store)
    engine.create_session(f"invalid-{mutation}", ["Q"])
    with pytest.raises(ResearchEventIntegrityError):
        ResearchSessionRecovery(store).checkpoint(
            engine, f"invalid-{mutation}",
            artifact_manifests=[manifest], artifact_store_dir=artifact_store,
        )
    with sqlite3.connect(store.database) as connection:
        row = connection.execute(
            "SELECT 1 FROM research_session_checkpoints WHERE session_id = ?",
            (f"invalid-{mutation}",),
        ).fetchone()
    assert row is None



def _learning_review_with_consumed_approval():
    registry = ApprovalRegistry(
        signing_key=b"w8.33-test-signing-key-material-0001",
        authorize_approver=lambda approver_id, digest: True,
        clock=lambda: 10.0,
    )
    envelope = {"session_id": "learning-session", "action": "EXPLORE", "review": "r1"}
    request_digest = approval_request_digest(envelope)
    issued = registry.issue(
        request_digest=request_digest,
        approver_id="human-reviewer",
        reason="approved priority adjustment",
        issued_at=5.0,
        expires_at=20.0,
    )
    consumed = registry.consume(
        issued["approval_id"],
        request_digest=request_digest,
        consumer_id="research-learning",
        now=10.0,
    )
    assert consumed["allowed"] is True
    payload = {
        "session_id": "learning-session",
        "action": "EXPLORE",
        "previous_adjustment": 0.0,
        "new_adjustment": 0.1,
        "approval_record_id": issued["approval_id"],
        "approval_request_digest": request_digest,
        "approver_id": "human-reviewer",
        "reason_digest": _digest("approved priority adjustment"),
        "report_digest": "b" * 64,
        "approved_at": 11.0,
    }
    review = {
        **payload,
        "adjustment_digest": _digest(payload),
        "priority_changed_automatically": False,
    }
    snapshot = {
        "priority_review_history": {"learning-session": [review]},
        "priority_overrides": {"learning-session": {"EXPLORE": 0.1}},
    }
    return registry, snapshot


def test_priority_review_restore_requires_matching_consumed_registry_record():
    registry, snapshot = _learning_review_with_consumed_approval()
    assert _validate_learning_approval_bindings(snapshot, registry) == 1


def test_priority_review_restore_rejects_missing_approval_registry():
    _, snapshot = _learning_review_with_consumed_approval()
    with pytest.raises(ResearchEventIntegrityError, match="requires a recovered approval registry"):
        _validate_learning_approval_bindings(snapshot, None)


def test_priority_review_restore_rejects_mismatched_approval_binding():
    registry, snapshot = _learning_review_with_consumed_approval()
    snapshot["priority_review_history"]["learning-session"][0][
        "approval_request_digest"
    ] = "c" * 64
    with pytest.raises(ResearchEventIntegrityError, match="does not match its consumed approval"):
        _validate_learning_approval_bindings(snapshot, registry)



def test_priority_review_and_consumed_approval_survive_two_fresh_process_restores(
    tmp_path,
):
    database = tmp_path / "priority-approval-recovery.sqlite3"
    signing_key = b"w8.34-integration-signing-key-material"
    registry = ApprovalRegistry(
        signing_key=signing_key,
        authorize_approver=lambda approver_id, digest: True,
        clock=lambda: 10.0,
    )
    envelope = {
        "session_id": "priority-recovery",
        "action": "EXPLORE",
        "review": "approved-priority-change",
    }
    request_digest = approval_request_digest(envelope)
    issued = registry.issue(
        request_digest=request_digest,
        approver_id="reviewer-1",
        reason="approved priority adjustment",
        issued_at=5.0,
        expires_at=20.0,
    )
    consumed = registry.consume(
        issued["approval_id"],
        request_digest=request_digest,
        consumer_id="research-learning",
        now=10.0,
    )
    assert consumed["allowed"] is True

    learning = ResearchLearningLedger(evidence_verifier=None)
    payload = {
        "session_id": "priority-recovery",
        "action": "EXPLORE",
        "previous_adjustment": 0.0,
        "new_adjustment": 0.15,
        "approval_record_id": issued["approval_id"],
        "approval_request_digest": request_digest,
        "approver_id": "reviewer-1",
        "reason_digest": _digest("approved priority adjustment"),
        "report_digest": "d" * 64,
        "approved_at": 11.0,
    }
    review = {
        **payload,
        "adjustment_digest": _digest(payload),
        "priority_changed_automatically": False,
    }
    learning._priority_review_history["priority-recovery"].append(review)
    learning._priority_overrides["priority-recovery"]["EXPLORE"] = 0.15

    first_store = ResearchEventStore(database)
    first = OpenEndedResearchOrchestrator({}, event_store=first_store)
    first.create_session("priority-recovery", ["Q"])
    ResearchSessionRecovery(first_store).checkpoint(
        first,
        "priority-recovery",
        learning_ledger=learning,
        approval_registry=registry,
    )

    def restore_fresh_process():
        orchestrator = OpenEndedResearchOrchestrator(
            {}, event_store=ResearchEventStore(database),
        )
        restored = ResearchSessionRecovery(orchestrator.event_store).restore(
            orchestrator,
            "priority-recovery",
            approval_signing_key=signing_key,
            authorize_approver=lambda approver_id, digest: True,
            approval_clock=lambda: 12.0,
            approval_validator=lambda record: True,
        )
        return restored

    first_restore = restore_fresh_process()
    first_bundle = first_restore["recovery_bundle"]
    assert first_restore["learning_ledger_restored"] is True
    assert first_restore["approval_registry_restored"] is True
    assert first_bundle.learning_ledger.priority_overrides_for_session(
        "priority-recovery",
    ) == {"EXPLORE": 0.15}
    assert first_bundle.approval_registry.record_snapshot(
        issued["approval_id"],
    )["status"] == "CONSUMED"
    assert first_bundle.approval_registry.record_snapshot(
        issued["approval_id"],
    )["consumed_at"] == 10.0
    assert first_restore["adapters_dispatched"] is False
    assert first_restore["external_effects_replayed"] is False

    second_restore = restore_fresh_process()
    second_bundle = second_restore["recovery_bundle"]
    assert second_bundle.learning_ledger.priority_overrides_for_session(
        "priority-recovery",
    ) == {"EXPLORE": 0.15}
    approval = second_bundle.approval_registry.record_snapshot(
        issued["approval_id"],
    )
    assert approval["status"] == "CONSUMED"
    assert approval["consumed_at"] == 10.0
    assert second_restore["adapters_dispatched"] is False
    assert second_restore["external_effects_replayed"] is False


def test_recovery_and_authorized_continuation_across_os_processes(tmp_path):
    """Exercise restore in separate interpreters, not just fresh Python objects."""
    import subprocess
    import sys
    from pathlib import Path

    from imia.research_scheduler import AdaptiveResearchScheduler, ResearchTaskSpec

    database = tmp_path / "os-process-recovery.sqlite3"
    store = ResearchEventStore(database)
    first = OpenEndedResearchOrchestrator({}, event_store=store)
    first.create_session("process-boundary", ["Q"])
    scheduler = AdaptiveResearchScheduler()
    scheduler.submit_many([
        ResearchTaskSpec(
            task_id="process-task",
            question_id="Q",
            priority=0.9,
            estimated_cost=1.0,
            max_attempts=4,
        )
    ])
    scheduler.schedule(available_budget=3.0)
    ResearchSessionRecovery(store).checkpoint(
        first, "process-boundary", scheduler=scheduler,
    )

    child = """
import json
import sys
from imia.open_ended_research_orchestrator import OpenEndedResearchOrchestrator
from imia.research_event_store import ResearchEventStore
from imia.research_session_recovery import ResearchSessionRecovery

database, phase = sys.argv[1], sys.argv[2]
store = ResearchEventStore(database)
orchestrator = OpenEndedResearchOrchestrator({}, event_store=store)
result = ResearchSessionRecovery(store).restore(orchestrator, "process-boundary")
bundle = result["recovery_bundle"]
assert result["adapters_dispatched"] is False
assert result["external_effects_replayed"] is False
task = bundle.scheduler.task_snapshot("process-task")
assert task["recovery_required"] is True

if phase == "first":
    resumed = bundle.authorize_interrupted_task_resume(
        "process-task", actual_cost=0.0,
        reason="first OS process reconciled the interrupted reservation",
        available_budget=3.0,
        policy_authorizer=lambda context: True,
        approval_validator=lambda context: True,
    )
    assert resumed["task_reserved"] is True
    started = bundle.authorize_reserved_task_start(
        "process-task",
        policy_authorizer=lambda context: True,
        approval_validator=lambda context: True,
    )
    assert started["task"]["status"] == "RUNNING"
    print(json.dumps({"phase": phase, "started": True}))
elif phase == "second":
    assert task["status"] == "RUNNING"
    assert task["attempts"] == 1
    resumed = bundle.authorize_interrupted_task_resume(
        "process-task", actual_cost=0.25,
        reason="second OS process reconciled the prior attempt",
        available_budget=3.0,
        policy_authorizer=lambda context: True,
        approval_validator=lambda context: True,
    )
    assert resumed["task_reserved"] is True
    assert resumed["task_started"] is False
    assert resumed["adapter_dispatched"] is False
    print(json.dumps({
        "phase": phase,
        "prior_attempt_preserved": task["attempts"],
        "re_reserved": resumed["task_reserved"],
        "task_started": resumed["task_started"],
    }))
else:
    raise AssertionError("unknown test phase")
"""
    project_root = Path(__file__).resolve().parents[1]

    def run_child(phase):
        completed = subprocess.run(
            [sys.executable, "-c", child, str(database), phase],
            cwd=project_root,
            check=True,
            capture_output=True,
            text=True,
        )
        return json.loads(completed.stdout.strip().splitlines()[-1])

    first_process = run_child("first")
    second_process = run_child("second")

    assert first_process == {"phase": "first", "started": True}
    assert second_process == {
        "phase": "second",
        "prior_attempt_preserved": 1,
        "re_reserved": True,
        "task_started": False,
    }
    assert store.verify("process-boundary")["valid"] is True

def test_restore_rejects_unsupported_session_checkpoint_schema_before_publish(tmp_path):
    database = tmp_path / "unsupported-session-schema.sqlite3"
    store = ResearchEventStore(database)
    engine = OpenEndedResearchOrchestrator({}, event_store=store)
    engine.create_session("unsupported-schema", ["Q"])
    ResearchSessionRecovery(store).checkpoint(engine, "unsupported-schema")

    with sqlite3.connect(database) as connection:
        connection.execute(
            "UPDATE research_session_checkpoints SET schema = ? WHERE session_id = ?",
            ("imia.research-session-checkpoint.v999", "unsupported-schema"),
        )

    restored_engine = OpenEndedResearchOrchestrator(
        {}, event_store=ResearchEventStore(database),
    )
    with pytest.raises(ResearchEventIntegrityError, match="unsupported checkpoint schema"):
        ResearchSessionRecovery(restored_engine.event_store).restore(
            restored_engine, "unsupported-schema",
        )
    assert "unsupported-schema" not in restored_engine.sessions
