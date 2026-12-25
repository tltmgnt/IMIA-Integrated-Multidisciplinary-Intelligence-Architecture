"""W8.37: integrated recovery across independent OS processes.

The subprocess boundaries are intentional: no Python object from the creating
process is reused by either recovery process. Host callbacks are deterministic
test doubles, not production identity or remote-effect attestations.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest


_SCRIPT = r'''
import json
import sys
from pathlib import Path

from imia.approval_registry import ApprovalRegistry, approval_request_digest
from imia.millennium_artifact_store import ingest_artifact_file
from imia.open_ended_research_orchestrator import OpenEndedResearchOrchestrator
from imia.research_event_store import ResearchEventStore
from imia.research_learning import ResearchLearningLedger
from imia.research_scheduler import AdaptiveResearchScheduler, ResearchTaskSpec
from imia.research_session_recovery import ResearchSessionRecovery

phase, database, artifact_dir, expected_path = sys.argv[1:]
database = Path(database)
artifact_dir = Path(artifact_dir)
expected_path = Path(expected_path)
key = b"w8-37-integrated-recovery-test-key-at-least-32-bytes"
session_id = "w8-37-integrated"

def host_authorizer(approver_id, request_digest):
    return approver_id == "reviewer" and len(request_digest) == 64

def make_engine(store):
    return OpenEndedResearchOrchestrator(
        {}, event_store=store, total_budget=10.0, max_questions=7,
    )

if phase == "create":
    store = ResearchEventStore(database)
    engine = make_engine(store)
    session = engine.create_session(session_id, ["Q1", "Q2"])
    session.state = "RUNNING"
    session.processed_questions.append("Q1")
    session.queue = [{"question": "Q2", "origin": "FOLLOW_UP"}]
    session.results = {"Q1": {"candidate": "candidate-1", "score": 0.7}}
    session.spent = 1.25
    session.remaining = 8.75
    engine._record(session, "SESSION_PROGRESS_RECORDED", {
        "processed_questions": ["Q1"], "remaining": 8.75,
    })

    scheduler = AdaptiveResearchScheduler(
        max_parallel_tasks=2, cpu_units=4, memory_mb=4096,
    )
    scheduler.submit_many([ResearchTaskSpec(
        task_id="task-1", question_id="Q2", priority=0.9,
        estimated_cost=2.0, cpu_units=1, memory_mb=512, max_attempts=3,
    )])
    scheduler.schedule(available_budget=10.0)
    scheduler.start("task-1")

    ledger = ResearchLearningLedger()
    ledger.register_forecast(
        forecast_id="forecast-1", session_id=session_id,
        candidate_id="candidate-1", question_id="Q2", action="EXPLORE",
        predicted_success_probability=0.7, baseline_success_probability=0.5,
        baseline_id="baseline-v1", predicted_cost=1.5,
        predicted_information_gain=0.6, predicted_uncertainty_reduction=0.4,
        predicted_feasibility=0.8, predicted_risk=0.2, forecasted_at=100.0,
    )

    registry = ApprovalRegistry(
        signing_key=key, authorize_approver=host_authorizer,
        clock=lambda: 125.0,
    )
    approval = registry.issue(
        request_digest=approval_request_digest({"operation": "resume-task"}),
        approver_id="reviewer", reason="approved recovery test",
        issued_at=100.0, expires_at=200.0,
    )
    registry.consume(
        approval["approval_id"], request_digest=approval["request_digest"],
        now=120.0,
    )

    source = artifact_dir / "source-evidence.txt"
    source.parent.mkdir(parents=True, exist_ok=True)
    source.write_text("W8.37 immutable evidence fixture\n", encoding="utf-8")
    artifact = ingest_artifact_file(
        source, artifact_dir / "objects", artifact_id="artifact-1",
        kind="research-evidence", source_url="https://example.org/evidence/1",
        source_revision="commit:0123456789abcdef", media_type="text/plain",
    )
    manifest = {name: value for name, value in artifact.items()
                if name != "storage_path"}
    recovery = ResearchSessionRecovery(store)
    recovery.checkpoint(
        engine, session_id, scheduler=scheduler, learning_ledger=ledger,
        approval_registry=registry, artifact_manifests=[manifest],
        artifact_store_dir=artifact_dir / "objects",
    )
    expected_scheduler = AdaptiveResearchScheduler.from_snapshot(
        scheduler.snapshot(), mark_interrupted=True,
    ).snapshot()
    expected = {
        "session": engine.snapshot(session_id),
        "scheduler": expected_scheduler,
        "learning": ledger.snapshot(),
        "approval": registry.snapshot(),
        "approval_id": approval["approval_id"],
        "request_digest": approval["request_digest"],
        "artifact": manifest,
        "artifact_store": str(artifact_dir / "objects"),
    }
    expected_path.write_text(json.dumps(expected, sort_keys=True), encoding="utf-8")
    print(json.dumps({"created": True, "session_event_count": len(session.events)}))

elif phase == "resume":
    expected = json.loads(expected_path.read_text(encoding="utf-8"))
    store = ResearchEventStore(database)
    engine = make_engine(store)
    calls = []
    restored = ResearchSessionRecovery(store).restore(
        engine, session_id, approval_signing_key=key,
        authorize_approver=host_authorizer, approval_clock=lambda: 125.0,
        artifact_store_dir=expected["artifact_store"],
    )
    bundle = restored["recovery_bundle"]
    assert restored["state"] == "PAUSED"
    assert restored["processed_questions"] == expected["session"]["processed_questions"]
    assert restored["queued_questions"] == expected["session"]["queued_questions"]
    assert restored["results"] == expected["session"]["results"]
    assert restored["spent"] == expected["session"]["spent"]
    assert restored["remaining"] == expected["session"]["remaining"]
    assert restored["question_limit"] == expected["session"]["question_limit"]
    assert bundle.scheduler.snapshot() == expected["scheduler"]
    assert bundle.learning_ledger.snapshot() == expected["learning"]
    assert bundle.approval_registry.snapshot() == expected["approval"]
    assert restored["artifact_manifests"] == [expected["artifact"]]
    assert restored["artifacts_reconciled"] == 1
    assert restored["adapters_dispatched"] is False
    assert restored["external_effects_replayed"] is False

    before = bundle.scheduler.task_snapshot("task-1")
    denied_contexts = []
    def deny_policy(context):
        denied_contexts.append(context)
        return False
    def should_not_be_called(_context):
        calls.append("approval")
        return True
    try:
        bundle.authorize_interrupted_task_resume(
            "task-1", actual_cost=0.25, reason="host reconciled no remote effect",
            available_budget=10.0, policy_authorizer=deny_policy,
            approval_validator=should_not_be_called,
        )
    except PermissionError:
        pass
    else:
        raise AssertionError("denied policy unexpectedly authorized task recovery")
    assert bundle.scheduler.task_snapshot("task-1") == before
    assert denied_contexts and calls == []

    def allow(context):
        return context["session_id"] == session_id
    def validate_approval(context):
        record = bundle.approval_registry.record_snapshot(expected["approval_id"])
        return (
            context["approval_registry_available"] is True
            and record["status"] == "CONSUMED"
            and record["request_digest"] == expected["request_digest"]
        )
    resumed = bundle.authorize_interrupted_task_resume(
        "task-1", actual_cost=0.25, reason="host reconciled no remote effect",
        available_budget=10.0, policy_authorizer=allow,
        approval_validator=validate_approval,
    )
    assert resumed["authorized"] is True
    assert resumed["task_reserved"] is True
    assert resumed["task_started"] is False
    assert resumed["adapter_dispatched"] is False
    started = bundle.authorize_reserved_task_start(
        "task-1", policy_authorizer=allow, approval_validator=validate_approval,
    )
    assert started["task"]["status"] == "RUNNING"
    assert started["task"]["attempts"] == 2
    assert started["adapter_dispatched"] is False
    assert started["external_effect_started"] is False
    assert bundle.learning_ledger.snapshot() == expected["learning"]
    assert bundle.approval_registry.record_snapshot(expected["approval_id"])["status"] == "CONSUMED"
    print(json.dumps({
        "resumed": True, "attempts": started["task"]["attempts"],
        "event_head": store.read_events(session_id)[-1]["event_digest"],
        "denied_without_mutation": True,
    }))

elif phase == "verify":
    expected = json.loads(expected_path.read_text(encoding="utf-8"))
    store = ResearchEventStore(database)
    engine = make_engine(store)
    restored = ResearchSessionRecovery(store).restore(
        engine, session_id, approval_signing_key=key,
        authorize_approver=host_authorizer, approval_clock=lambda: 125.0,
        artifact_store_dir=expected["artifact_store"],
    )
    bundle = restored["recovery_bundle"]
    task = bundle.scheduler.task_snapshot("task-1")
    assert restored["state"] == "PAUSED"
    assert restored["processed_questions"] == expected["session"]["processed_questions"]
    assert restored["queued_questions"] == expected["session"]["queued_questions"]
    assert restored["results"] == expected["session"]["results"]
    assert task["status"] == "RUNNING"
    assert task["attempts"] == 2
    assert task["recovery_required"] is True
    assert task["actual_cost"] == 0.25
    assert task["reservation"]["estimated_cost"] == 2.0
    assert bundle.learning_ledger.snapshot() == expected["learning"]
    approval = bundle.approval_registry.record_snapshot(expected["approval_id"])
    assert approval["status"] == "CONSUMED"
    assert approval["request_digest"] == expected["request_digest"]
    assert restored["artifact_manifests"] == [expected["artifact"]]
    assert restored["artifacts_reconciled"] == 1
    assert restored["adapters_dispatched"] is False
    assert restored["external_effects_replayed"] is False
    events = store.read_events(session_id)
    starts = [event for event in events
              if event["event_type"] == "TASK_START_AUTHORIZED"]
    assert len(starts) == 1
    assert starts[0]["payload"]["attempt"] == 2
    assert starts[0]["payload"]["adapter_dispatched"] is False
    assert events[-1]["event_type"] == "SESSION_RECOVERED_INERT"
    assert engine.audit_is_valid(session_id)
    assert bundle.scheduler.audit_is_valid()
    print(json.dumps({
        "verified": True, "attempts": task["attempts"],
        "event_count": len(events), "event_head": events[-1]["event_digest"],
        "artifact_count": restored["artifacts_reconciled"],
    }))
else:
    raise SystemExit("unknown phase")
'''


def _run_phase(phase: str, database: Path, artifact_dir: Path, expected: Path):
    result = subprocess.run(
        [sys.executable, "-c", _SCRIPT, phase, str(database), str(artifact_dir), str(expected)],
        cwd=Path(__file__).resolve().parents[1],
        text=True, capture_output=True, check=False, timeout=30,
        env=os.environ.copy(),
    )
    assert result.returncode == 0, (
        f"{phase} subprocess failed\nstdout:\n{result.stdout}\nstderr:\n{result.stderr}"
    )
    return json.loads(result.stdout.strip().splitlines()[-1])


@pytest.mark.integration
def test_complete_recovery_bundle_survives_three_independent_processes(tmp_path):
    database = tmp_path / "integrated-recovery.sqlite3"
    artifact_dir = tmp_path / "artifact-store"
    expected = tmp_path / "expected.json"

    created = _run_phase("create", database, artifact_dir, expected)
    assert created["created"] is True

    resumed = _run_phase("resume", database, artifact_dir, expected)
    assert resumed["resumed"] is True
    assert resumed["denied_without_mutation"] is True
    assert resumed["attempts"] == 2

    verified = _run_phase("verify", database, artifact_dir, expected)
    assert verified["verified"] is True
    assert verified["attempts"] == 2
    assert verified["artifact_count"] == 1
    assert verified["event_count"] >= 5
