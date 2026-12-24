import pytest

from imia.approval_registry import ApprovalRegistry
from imia.open_ended_research_orchestrator import OpenEndedResearchOrchestrator
from imia.research_learning import canonical_digest
from imia.research_scheduler import AdaptiveResearchScheduler, ResearchTaskSpec
from imia.research_state_store import ResearchStateStore


def make_engine(store, *, evidence_verifier=None, approval_registry=None):
    return OpenEndedResearchOrchestrator(
        {"EXPLORE": lambda context: {"explored": context["question"]}},
        total_budget=10,
        max_questions=5,
        state_store=store,
        evidence_verifier=evidence_verifier,
        approval_registry=approval_registry,
    )


def test_checkpoint_round_trip_restores_and_continues_from_fresh_store(tmp_path):
    database = tmp_path / "rehydrate.sqlite"
    with ResearchStateStore(database) as store:
        first = make_engine(store)
        first.create_session("session-1", ["question-1", "question-2"])
        partial = first.run("session-1", max_cycles=1)
        assert partial["state"] == "PAUSED"
        assert partial["processed_questions"] == ["question-1"]
        checkpoint = first.checkpoint_session("session-1", created_at=100.0)
        assert checkpoint["checkpoint"]["event_sequence"] == partial["event_count"]
        assert store.snapshot("session-1")["latest_checkpoint"] == checkpoint["checkpoint"]["checkpoint_id"]
        event_count = store.snapshot("session-1")["event_count"]
        duplicate = first.checkpoint_session("session-1", created_at=101.0)
        assert duplicate["checkpoint"]["decision"] == "ALREADY_STORED"
        assert store.snapshot("session-1")["event_count"] == event_count
        first._record(first.sessions["session-1"], "AUDIT_NOOP", {"note": "state unchanged"})
        refreshed = first.checkpoint_session("session-1", created_at=102.0)
        assert refreshed["checkpoint"]["decision"] == "CHECKPOINT_COMMITTED"
        assert store.snapshot("session-1")["event_count"] == event_count + 2

    with ResearchStateStore(database) as reopened:
        second = make_engine(reopened)
        restored = second.restore_session("session-1")
        assert restored["recovery_required"] is False
        assert restored["state"] == "PAUSED"
        assert restored["seed_questions"] == ["question-1", "question-2"]
        assert restored["processed_questions"] == ["question-1"]
        assert [item["question"] for item in restored["queued_questions"]] == ["question-2"]
        completed = second.run("session-1", max_cycles=1)
        assert completed["state"] == "EXHAUSTED"
        assert completed["processed_questions"] == ["question-1", "question-2"]
        assert completed["audit_valid"] is True


def test_restore_reverifies_learning_evidence_and_restores_approved_priority(tmp_path):
    database = tmp_path / "learning-rehydrate.sqlite"
    verifier = lambda request: request["evidence_payload"].get("authenticated") is True
    approval = ApprovalRegistry(
        signing_key=b"w8-9-recovery-approval-key-at-least-32-bytes",
        authorize_approver=lambda actor, digest: actor == "human:research-chair" and len(digest) == 64,
        clock=lambda: 300.0,
    )
    with ResearchStateStore(database) as store:
        engine = make_engine(store, evidence_verifier=verifier, approval_registry=approval)
        engine.create_session("session-1", ["question"])
        for index, status in enumerate(("SUCCESS", "FAILURE", "SUCCESS")):
            forecast_id = f"forecast-{index}"
            engine.register_research_forecast(
                "session-1", forecast_id=forecast_id, candidate_id=f"candidate-{index}",
                question_id=f"question-{index}", action="EXPLORE",
                predicted_success_probability=0.7, baseline_success_probability=0.5,
                baseline_id="fixed-baseline-v1", predicted_cost=1,
                predicted_information_gain=0.6, predicted_uncertainty_reduction=0.5,
                predicted_feasibility=0.8, predicted_risk=0.2, forecasted_at=100,
            )
            evidence = {"authenticated": True, "outcome": status, "index": index}
            engine.record_research_outcome(
                "session-1", outcome_id=f"outcome-{index}", forecast_id=forecast_id,
                status=status, actual_cost=1,
                actual_information_gain=0.5, actual_uncertainty_reduction=0.4,
                evidence_ref=f"artifact://{forecast_id}", evidence_source_id="trusted-fixture",
                evidence_payload=evidence, evidence_digest=canonical_digest(evidence),
                observed_at=200,
            )
        envelope = engine.build_priority_review_envelope(
            "session-1", "EXPLORE", 0.2, reason="Verified forecasts beat the fixed baseline.",
        )
        record = approval.issue(
            request_digest=envelope["request_digest"],
            approver_id="human:research-chair",
            reason="Approve bounded priority adjustment",
            expires_at=400,
        )
        engine.apply_priority_review(
            "session-1", "EXPLORE", 0.2,
            reason="Verified forecasts beat the fixed baseline.",
            approval_record_id=record["approval_id"],
        )
        engine.checkpoint_session("session-1", created_at=250)
        assert any(
            item["artifact_id"] == "outcome-evidence:outcome-0"
            and item["artifact_type"] == "RESEARCH_OUTCOME_EVIDENCE"
            for item in store.artifacts("session-1")
        )

    with ResearchStateStore(database) as reopened:
        restored_approval_registry = ApprovalRegistry(
            signing_key=b"new-independent-approval-key-at-least-32-bytes",
            authorize_approver=lambda actor, digest: True,
            clock=lambda: 300.0,
        )
        restored = make_engine(
            reopened, evidence_verifier=verifier, approval_registry=restored_approval_registry,
        )
        snapshot = restored.restore_session("session-1")
        report = restored.research_learning_report("session-1")
        assert report["metrics"]["verified_outcome_count"] == 3
        assert report["priority_overrides"]["EXPLORE"] == 0.2
        assert report["suspended_priority_overrides"] == {}
        assert report["priority_changed_by_human_approval"] is True
        assert all(item.evidence_verified for item in restored.learning_ledger.outcomes.values())
        # Consumed approval records are not reconstructed from the session event log.
        assert restored_approval_registry.snapshot()["records"] == []
        assert snapshot["recovery_required"] is False

    # Without a verifier, the signed history is preserved but the adjustment is suspended.
    with ResearchStateStore(database) as reopened:
        restored_without_verifier = make_engine(reopened)
        restored_without_verifier.restore_session("session-1")
        report_without_verifier = restored_without_verifier.research_learning_report("session-1")
        assert report_without_verifier["priority_overrides"] == {}
        assert report_without_verifier["suspended_priority_overrides"]["EXPLORE"] == 0.2
        assert restored_without_verifier.learning_ledger.priority_overrides_for_session(
            "session-1"
        ) == {}


def test_missing_evidence_verifier_restores_outcomes_as_unverified(tmp_path):
    database = tmp_path / "unverified-restore.sqlite"
    with ResearchStateStore(database) as store:
        engine = make_engine(store, evidence_verifier=lambda _: True)
        engine.create_session("session-1", ["question"])
        engine.register_research_forecast(
            "session-1", forecast_id="forecast-1", candidate_id="candidate-1",
            question_id="question-1", action="EXPLORE",
            predicted_success_probability=0.7, baseline_success_probability=0.5,
            baseline_id="baseline-v1", predicted_cost=1,
            predicted_information_gain=0.6, predicted_uncertainty_reduction=0.5,
            predicted_feasibility=0.8, predicted_risk=0.2, forecasted_at=100,
        )
        evidence = {"authenticated": True}
        engine.record_research_outcome(
            "session-1", outcome_id="outcome-1", forecast_id="forecast-1",
            status="SUCCESS", actual_cost=1,
            actual_information_gain=0.5, actual_uncertainty_reduction=0.4,
            evidence_ref="artifact://forecast-1", evidence_source_id="source",
            evidence_payload=evidence, evidence_digest=canonical_digest(evidence),
            observed_at=200,
        )
        engine.checkpoint_session("session-1", created_at=250)

    with ResearchStateStore(database) as reopened:
        restored = make_engine(reopened)
        restored.restore_session("session-1")
        outcome = restored.learning_ledger.outcomes["forecast-1"]
        assert outcome.evidence_verified is False
        assert outcome.evidence_verification_status == "RESTORE_REVERIFY_REQUIRED"
        assert restored.research_learning_report("session-1")["metrics"]["verified_outcome_count"] == 0


def test_interrupted_scheduler_task_requires_one_time_approved_recovery(tmp_path):
    database = tmp_path / "interrupted.sqlite"
    approval = ApprovalRegistry(
        signing_key=b"w8-9-interrupted-recovery-key-at-least-32-bytes",
        authorize_approver=lambda actor, digest: actor == "human:operator" and len(digest) == 64,
        clock=lambda: 500.0,
    )
    with ResearchStateStore(database) as store:
        engine = make_engine(store, approval_registry=approval)
        session = engine.create_session("session-1", ["question"])
        session.scheduler.submit_many([
            ResearchTaskSpec(
                task_id="task-1", question_id="question-1", priority=0.8,
                estimated_cost=1, cpu_units=1, memory_mb=256,
            )
        ])
        session.scheduler.schedule(available_budget=10)
        session.scheduler.start("task-1")
        engine.checkpoint_session("session-1", created_at=100)

    with ResearchStateStore(database) as reopened:
        new_approval_registry = ApprovalRegistry(
            signing_key=b"w8-9-new-recovery-approval-key-at-least-32-bytes",
            authorize_approver=lambda actor, digest: actor == "human:operator" and len(digest) == 64,
            clock=lambda: 500.0,
        )
        restored = make_engine(reopened, approval_registry=new_approval_registry)
        snapshot = restored.restore_session("session-1")
        assert snapshot["recovery_required"] is True
        assert snapshot["state"] == "RECOVERY_REQUIRED"
        assert snapshot["scheduler"]["tasks"][0]["status"] == "INTERRUPTED"
        assert snapshot["scheduler"]["reserved"]["slots"] == 0
        assert restored.sessions["session-1"].scheduler.schedule(available_budget=10)["assigned"] == []
        with pytest.raises(PermissionError, match="approved recovery decision"):
            restored.run("session-1")

        envelope = restored.build_recovery_approval_envelope(
            "session-1", decision="ABANDON_SESSION", reason="Operator reviewed interrupted task.",
        )
        record = new_approval_registry.issue(
            request_digest=envelope["request_digest"],
            approver_id="human:operator",
            reason="Abandon interrupted task after restart",
            expires_at=600,
        )
        result = restored.resolve_session_recovery(
            "session-1", decision="ABANDON_SESSION",
            reason="Operator reviewed interrupted task.",
            approval_record_id=record["approval_id"],
        )
        assert result["state"] == "ABANDONED"
        assert result["recovery_required"] is False
        assert new_approval_registry.record_snapshot(record["approval_id"])["status"] == "CONSUMED"
        recovery_event = reopened.events("session-1")[-1]
        assert recovery_event["event_type"] == "SESSION_RECOVERY_DECIDED"
        assert recovery_event["payload"]["recovery_details"]["interrupted_task_ids"] == ["task-1"]
        assert recovery_event["payload"]["approval_envelope"]["decision"] == "ABANDON_SESSION"


def test_uncheckpointed_events_force_recovery_instead_of_silent_resume(tmp_path):
    database = tmp_path / "uncheckpointed.sqlite"
    with ResearchStateStore(database) as store:
        engine = make_engine(store)
        engine.create_session("session-1", ["question-1"])
        engine.checkpoint_session("session-1", created_at=100)
        engine._record(
            engine.sessions["session-1"], "ACTION_EXECUTED",
            {"action": "EXPLORE", "action_id": "interrupted-action-1",
             "output_digest": "a" * 64},
        )

    with ResearchStateStore(database) as reopened:
        restored = make_engine(reopened)
        snapshot = restored.restore_session("session-1")
        assert snapshot["recovery_required"] is True
        assert snapshot["state"] == "RECOVERY_REQUIRED"
        assert len(snapshot["recovery_details"]["uncheckpointed_events"]) == 1


def test_corrupted_checkpoint_or_event_chain_fails_closed(tmp_path):
    database = tmp_path / "corrupt-checkpoint.sqlite"
    with ResearchStateStore(database) as store:
        engine = make_engine(store)
        engine.create_session("session-1", ["question"])
        engine.checkpoint_session("session-1", created_at=100)
        store._connection.execute(
            "UPDATE research_checkpoints SET payload_json = ? WHERE session_id = ?",
            ('{"schema":"imia.research-session-checkpoint.v1","session":{}}', "session-1"),
        )
        assert store.verify_session("session-1")["audit_valid"] is False
        with pytest.raises(ValueError, match="audit is invalid"):
            make_engine(store).restore_session("session-1")


def test_scheduler_restore_rejects_incomplete_reservations():
    scheduler = AdaptiveResearchScheduler()
    scheduler.submit_many([
        ResearchTaskSpec(
            task_id="task-1", question_id="question-1", priority=0.8,
            estimated_cost=1, cpu_units=1, memory_mb=256,
        )
    ])
    scheduler.schedule(available_budget=10)
    snapshot = scheduler.snapshot()
    snapshot["tasks"][0]["reservation"] = {}
    with pytest.raises(ValueError, match="reservation is inconsistent"):
        AdaptiveResearchScheduler.from_snapshot(snapshot)


def test_checkpoint_store_rejects_unsupported_schema(tmp_path):
    with (
        ResearchStateStore(tmp_path / "unsupported.sqlite") as store,
        pytest.raises(ValueError, match="unsupported checkpoint schema"),
    ):
        store.commit_checkpoint(
            "session-1", {"schema": "imia.research-session-checkpoint.v1"},
            created_at=100,
        )



def test_restore_rejects_missing_durable_evidence_artifact(tmp_path):
    database = tmp_path / "missing-evidence-artifact.sqlite"
    with ResearchStateStore(database) as store:
        engine = make_engine(store, evidence_verifier=lambda _: True)
        engine.create_session("session-1", ["question"])
        engine.register_research_forecast(
            "session-1", forecast_id="forecast-1", candidate_id="candidate-1",
            question_id="question-1", action="EXPLORE",
            predicted_success_probability=0.7, baseline_success_probability=0.5,
            baseline_id="baseline-v1", predicted_cost=1,
            predicted_information_gain=0.6, predicted_uncertainty_reduction=0.5,
            predicted_feasibility=0.8, predicted_risk=0.2, forecasted_at=100,
        )
        evidence = {"authenticated": True, "reading": 42}
        engine.record_research_outcome(
            "session-1", outcome_id="outcome-1", forecast_id="forecast-1",
            status="SUCCESS", actual_cost=1,
            actual_information_gain=0.5, actual_uncertainty_reduction=0.4,
            evidence_ref="artifact://forecast-1", evidence_source_id="source",
            evidence_payload=evidence, evidence_digest=canonical_digest(evidence),
            observed_at=200,
        )
        engine.checkpoint_session("session-1", created_at=250)
        store._connection.execute(
            "DELETE FROM research_artifacts WHERE session_id = ? AND artifact_id = ?",
            ("session-1", "outcome-evidence:outcome-1"),
        )

    with ResearchStateStore(database) as reopened:
        restored = make_engine(reopened, evidence_verifier=lambda _: True)
        with pytest.raises(ValueError, match="durable evidence artifact is missing"):
            restored.restore_session("session-1")



def test_checkpoint_rejects_running_session(tmp_path):
    with ResearchStateStore(tmp_path / "running.sqlite") as store:
        engine = make_engine(store)
        session = engine.create_session("session-1", ["question"])
        session.state = "RUNNING"
        with pytest.raises(ValueError, match="non-running session boundaries"):
            engine.checkpoint_session("session-1", created_at=100)
        assert store.latest_checkpoint("session-1") is None
