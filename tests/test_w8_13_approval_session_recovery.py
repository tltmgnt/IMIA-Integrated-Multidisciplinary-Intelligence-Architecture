"""W8.13 approval-registry session recovery integration tests."""

import sqlite3

import pytest

from imia.approval_registry import ApprovalRegistry, approval_request_digest
from imia.open_ended_research_orchestrator import OpenEndedResearchOrchestrator
from imia.research_event_store import ResearchEventIntegrityError, ResearchEventStore
from imia.research_session_recovery import ResearchSessionRecovery


KEY = b"session-recovery-approval-key-at-least-32-bytes"


def _registry():
    return ApprovalRegistry(
        signing_key=KEY,
        authorize_approver=lambda approver, digest: True,
        clock=lambda: 125.0,
    )


def _issued(registry):
    return registry.issue(
        request_digest=approval_request_digest({"operation": "external-action"}),
        approver_id="reviewer",
        reason="approved by test fixture",
        issued_at=100.0,
        expires_at=200.0,
    )


def _session(database, session_id):
    store = ResearchEventStore(database)
    engine = OpenEndedResearchOrchestrator({}, event_store=store)
    engine.create_session(session_id, ["question"])
    return store, engine


def test_session_restore_preserves_consumed_approval_and_requires_host_trust(tmp_path):
    database = tmp_path / "approval-session.sqlite3"
    store, engine = _session(database, "approval-session")
    registry = _registry()
    approval = _issued(registry)
    registry.consume(
        approval["approval_id"], request_digest=approval["request_digest"], now=120.0,
    )
    recovery = ResearchSessionRecovery(store)
    checkpoint = recovery.checkpoint(
        engine, "approval-session", approval_registry=registry,
    )
    assert checkpoint["approval_registry_checkpointed"] is True

    restored_engine = OpenEndedResearchOrchestrator(
        {}, event_store=ResearchEventStore(database),
    )
    with pytest.raises(ResearchEventIntegrityError, match="requires host"):
        ResearchSessionRecovery(restored_engine.event_store).restore(
            restored_engine, "approval-session",
        )
    assert "approval-session" not in restored_engine.sessions

    restored = ResearchSessionRecovery(restored_engine.event_store).restore(
        restored_engine, "approval-session",
        approval_signing_key=KEY,
        authorize_approver=lambda approver, digest: True,
        approval_clock=lambda: 125.0,
    )
    assert restored["approval_registry_restored"] is True
    restored_registry = restored["approval_registry"]
    assert restored_registry.snapshot()["records"] == registry.snapshot()["records"]
    denied = restored_registry.consume(
        approval["approval_id"], request_digest=approval["request_digest"], now=125.0,
    )
    assert denied["allowed"] is False


def test_approval_checkpoint_tampering_fails_closed(tmp_path):
    database = tmp_path / "approval-tampered.sqlite3"
    store, engine = _session(database, "approval-tampered")
    registry = _registry()
    _issued(registry)
    ResearchSessionRecovery(store).checkpoint(
        engine, "approval-tampered", approval_registry=registry,
    )
    with sqlite3.connect(database) as connection:
        connection.execute(
            "UPDATE research_approval_checkpoints SET snapshot_json = ? WHERE session_id = ?",
            ('{"schema":"tampered"}', "approval-tampered"),
        )

    restored_engine = OpenEndedResearchOrchestrator(
        {}, event_store=ResearchEventStore(database),
    )
    with pytest.raises(ResearchEventIntegrityError, match="digest"):
        ResearchSessionRecovery(restored_engine.event_store).restore(
            restored_engine, "approval-tampered",
            approval_signing_key=KEY,
            authorize_approver=lambda *_: True,
        )
    assert "approval-tampered" not in restored_engine.sessions


def test_checkpoint_without_approval_registry_removes_prior_snapshot(tmp_path):
    database = tmp_path / "approval-cleared.sqlite3"
    store, engine = _session(database, "approval-cleared")
    recovery = ResearchSessionRecovery(store)
    recovery.checkpoint(engine, "approval-cleared", approval_registry=_registry())
    result = recovery.checkpoint(engine, "approval-cleared")
    assert result["approval_registry_checkpointed"] is False
    with sqlite3.connect(database) as connection:
        count = connection.execute(
            "SELECT COUNT(*) FROM research_approval_checkpoints WHERE session_id = ?",
            ("approval-cleared",),
        ).fetchone()[0]
    assert count == 0


def test_restore_returns_one_inert_bundle_for_all_recovered_components(tmp_path):
    from imia.research_learning import ResearchLearningLedger
    from imia.research_scheduler import AdaptiveResearchScheduler, ResearchTaskSpec

    database = tmp_path / "complete-session.sqlite3"
    store, engine = _session(database, "complete-session")
    scheduler = AdaptiveResearchScheduler()
    scheduler.submit_many([ResearchTaskSpec(
        task_id="task-1", question_id="question", priority=0.8, estimated_cost=1.0,
    )])
    scheduler.schedule(available_budget=2.0)
    scheduler.start("task-1")
    ledger = ResearchLearningLedger()
    registry = _registry()
    approval = _issued(registry)
    registry.consume(
        approval["approval_id"], request_digest=approval["request_digest"], now=120.0,
    )
    ResearchSessionRecovery(store).checkpoint(
        engine, "complete-session", scheduler=scheduler,
        learning_ledger=ledger, approval_registry=registry,
    )

    restored_engine = OpenEndedResearchOrchestrator(
        {}, event_store=ResearchEventStore(database),
    )
    result = ResearchSessionRecovery(restored_engine.event_store).restore(
        restored_engine, "complete-session",
        approval_signing_key=KEY,
        authorize_approver=lambda approver, digest: True,
        approval_clock=lambda: 125.0,
    )
    bundle = result["recovery_bundle"]
    assert bundle.session is restored_engine.sessions["complete-session"]
    assert bundle.scheduler is result["scheduler"]
    assert bundle.learning_ledger is result["learning_ledger"]
    assert bundle.approval_registry is result["approval_registry"]
    assert bundle.policy_state == "RECOVERED_INERT"
    assert bundle.requires_explicit_authorization is True
    assert bundle.adapters_dispatched is False
    assert bundle.external_effects_replayed is False
    assert bundle.scheduler.tasks["task-1"].recovery_required is True
    with pytest.raises(ValueError, match="explicit recovery"):
        bundle.scheduler.start("task-1")
    assert bundle.approval_registry.consume(
        approval["approval_id"], request_digest=approval["request_digest"], now=125.0,
    )["allowed"] is False

    # A second process must recover every component from the same checkpoint
    # after the first restore has durably appended its inert-recovery event.
    first_restore_event_count = len(
        restored_engine.event_store.read_events("complete-session")
    )
    second_store = ResearchEventStore(database)
    second_engine = OpenEndedResearchOrchestrator({}, event_store=second_store)
    second_result = ResearchSessionRecovery(second_store).restore(
        second_engine, "complete-session",
        approval_signing_key=KEY,
        authorize_approver=lambda approver, digest: True,
        approval_clock=lambda: 125.0,
    )
    second_bundle = second_result["recovery_bundle"]
    second_events = second_store.read_events("complete-session")
    assert second_result["restored"] is True
    assert len(second_events) == first_restore_event_count + 1
    assert second_bundle.scheduler is not None
    assert second_bundle.scheduler.tasks["task-1"].recovery_required is True
    assert second_bundle.learning_ledger is not None
    assert second_bundle.learning_ledger.snapshot() == ledger.snapshot()
    assert second_bundle.approval_registry is not None
    assert second_bundle.approval_registry.consume(
        approval["approval_id"], request_digest=approval["request_digest"], now=125.0,
    )["allowed"] is False
    assert second_bundle.adapters_dispatched is False
    assert second_bundle.external_effects_replayed is False


def test_recovery_event_write_failure_does_not_publish_partial_session(tmp_path, monkeypatch):
    database = tmp_path / "recovery-event-failure.sqlite3"
    store, engine = _session(database, "event-failure")
    ResearchSessionRecovery(store).checkpoint(engine, "event-failure")

    restored_store = ResearchEventStore(database)
    restored_engine = OpenEndedResearchOrchestrator(
        {}, event_store=restored_store,
    )
    before_events = restored_store.read_events("event-failure")

    def fail_append(*args, **kwargs):
        raise OSError("simulated durable event-store failure")

    monkeypatch.setattr(
        ResearchSessionRecovery, "_append_recovery_event_and_advance_checkpoints",
        lambda *args, **kwargs: fail_append(),
    )
    with pytest.raises(OSError, match="durable event-store failure"):
        ResearchSessionRecovery(restored_store).restore(
            restored_engine, "event-failure",
        )

    assert "event-failure" not in restored_engine.sessions
    assert restored_store.read_events("event-failure") == before_events


def test_repeated_fresh_process_restore_keeps_checkpoint_current(tmp_path):
    database = tmp_path / "repeat-recovery.sqlite3"
    store, engine = _session(database, "repeat-recovery")
    ResearchSessionRecovery(store).checkpoint(engine, "repeat-recovery")

    first_engine = OpenEndedResearchOrchestrator(
        {}, event_store=ResearchEventStore(database),
    )
    first = ResearchSessionRecovery(first_engine.event_store).restore(
        first_engine, "repeat-recovery",
    )
    first_count = len(first_engine.event_store.read_events("repeat-recovery"))
    assert first["restored"] is True

    second_store = ResearchEventStore(database)
    second_engine = OpenEndedResearchOrchestrator({}, event_store=second_store)
    second = ResearchSessionRecovery(second_store).restore(
        second_engine, "repeat-recovery",
    )
    second_events = second_store.read_events("repeat-recovery")
    assert second["restored"] is True
    assert len(second_events) == first_count + 1
    assert second_events[-1]["event_type"] == "SESSION_RECOVERED_INERT"
    # The checkpoint captured a CREATED session; only an interrupted RUNNING
    # session is downgraded to PAUSED during inert recovery.
    assert second_engine.sessions["repeat-recovery"].state == "CREATED"



def test_interrupted_task_resume_requires_policy_and_approval_then_reserves_resources(tmp_path):
    from imia.research_learning import ResearchLearningLedger
    from imia.research_scheduler import AdaptiveResearchScheduler, ResearchTaskSpec

    database = tmp_path / "authorized-resume.sqlite3"
    store, engine = _session(database, "authorized-resume")
    scheduler = AdaptiveResearchScheduler()
    scheduler.submit_many([ResearchTaskSpec(
        task_id="task-resume", question_id="question", priority=0.9,
        estimated_cost=1.0, max_attempts=2,
    )])
    scheduler.schedule(available_budget=2.0)
    scheduler.start("task-resume")
    ResearchSessionRecovery(store).checkpoint(
        engine, "authorized-resume", scheduler=scheduler,
        learning_ledger=ResearchLearningLedger(), approval_registry=_registry(),
    )

    restored_store = ResearchEventStore(database)
    restored_engine = OpenEndedResearchOrchestrator({}, event_store=restored_store)
    restored = ResearchSessionRecovery(restored_store).restore(
        restored_engine, "authorized-resume",
        approval_signing_key=KEY,
        authorize_approver=lambda approver, digest: True,
        approval_clock=lambda: 125.0,
    )
    bundle = restored["recovery_bundle"]
    assert bundle.scheduler.tasks["task-resume"].recovery_required is True

    context_seen = []
    with pytest.raises(PermissionError, match="policy authorization denied"):
        bundle.authorize_interrupted_task_resume(
            "task-resume", actual_cost=0.0, reason="host confirmed safe retry",
            available_budget=2.0,
            policy_authorizer=lambda context: False,
            approval_validator=lambda context: context_seen.append(context) or True,
        )
    assert context_seen == []

    with pytest.raises(PermissionError, match="approval validation denied"):
        bundle.authorize_interrupted_task_resume(
            "task-resume", actual_cost=0.0, reason="host confirmed safe retry",
            available_budget=2.0,
            policy_authorizer=lambda context: True,
            approval_validator=lambda context: False,
        )
    assert bundle.scheduler.tasks["task-resume"].recovery_required is True

    result = bundle.authorize_interrupted_task_resume(
        "task-resume", actual_cost=0.25, reason="host confirmed safe retry",
        available_budget=2.0,
        policy_authorizer=lambda context: context["session_state"] == "CREATED",
        approval_validator=lambda context: context["approval_registry_available"] is True,
    )
    assert result["authorized"] is True
    assert result["policy_authorized"] is True
    assert result["approval_validated"] is True
    assert result["task_reserved"] is True
    assert result["task_started"] is False
    assert result["adapter_dispatched"] is False
    assert result["external_effect_replayed"] is False
    assert bundle.scheduler.tasks["task-resume"].status == "SCHEDULED"
    assert bundle.scheduler.tasks["task-resume"].recovery_required is False
    assert bundle.scheduler.audit_is_valid()
