import pytest

from imia.approval_registry import ApprovalRegistry
from imia.open_ended_research_orchestrator import OpenEndedResearchOrchestrator
from imia.research_learning import ResearchLearningLedger, canonical_digest
from imia.research_scheduler import AdaptiveResearchScheduler, ResearchTaskSpec
from imia.research_state_store import ResearchStateStore


def _adapters():
    return {
        "EXPLORE": lambda _: {"observed": True},
        "GENERATE_HYPOTHESIS": lambda _: {"hypotheses": []},
        "FORM_COMPETING_THEORIES": lambda _: {"theories": []},
        "DESIGN_EXPERIMENT": lambda _: {"design": "bounded fixture"},
        "RUN_INTERNAL_EXPERIMENT": lambda _: {"measurement": 7},
        "INVESTIGATE_CONTRADICTION": lambda _: {"findings": []},
        "CROSS_DOMAIN_SEARCH": lambda _: {"matches": []},
        "REVISE_HYPOTHESIS": lambda _: {"revision": "none"},
    }


def test_session_checkpoint_restores_in_fresh_orchestrator_and_requires_explicit_resume(tmp_path):
    database = tmp_path / "session-recovery.sqlite"
    with ResearchStateStore(database) as store:
        first = OpenEndedResearchOrchestrator(
            _adapters(), total_budget=10, state_store=store,
        )
        first.create_session("session-1", ["question"])
        before = first.run("session-1", max_cycles=1)
        checkpoint = first.checkpoint_session("session-1")
        assert checkpoint["decision"] == "CHECKPOINTED"
        assert store.verify_session("session-1")["audit_valid"] is True
        saved_checkpoint = store.get_checkpoint("session-1")
        latest_event = store.events("session-1")[-1]
        retry = store.append_event_and_checkpoint(
            "session-1", latest_event, saved_checkpoint,
        )
        assert retry["decision"] == "ALREADY_STORED"
        checkpoint_event_count = store.get_checkpoint("session-1")["store_integrity"]["event_count"]
        assert checkpoint_event_count == store.snapshot("session-1")["event_count"]

    with ResearchStateStore(database) as reopened:
        second = OpenEndedResearchOrchestrator(
            _adapters(), total_budget=10, state_store=reopened,
        )
        restored = second.restore_session("session-1")
        assert restored["restore"]["restored"] is True
        assert restored["restore"]["automatic_resume"] is False
        assert restored["restore"]["explicit_resume_required"] is True
        assert restored["session"]["processed_questions"] == before["processed_questions"]
        assert restored["session"]["results"] == before["results"]
        resumed = second.run("session-1", max_cycles=1)
        assert resumed["event_count"] > restored["session"]["event_count"]
        second.checkpoint_session("session-1")
        assert reopened.verify_session("session-1")["audit_valid"] is True


def test_checkpoint_fails_closed_when_event_log_moves_past_checkpoint(tmp_path):
    database = tmp_path / "stale-checkpoint.sqlite"
    with ResearchStateStore(database) as store:
        engine = OpenEndedResearchOrchestrator(
            _adapters(), total_budget=10, state_store=store,
        )
        engine.create_session("session-2", ["question"])
        engine.checkpoint_session("session-2")
        store.put_artifact("session-2", "late-artifact", "TEST", {"fixture": True})
        with pytest.raises(ValueError, match="stale"):
            store.get_checkpoint("session-2")


def test_checkpoint_digest_tampering_is_rejected(tmp_path):
    database = tmp_path / "tampered-checkpoint.sqlite"
    with ResearchStateStore(database) as store:
        engine = OpenEndedResearchOrchestrator(
            _adapters(), total_budget=10, state_store=store,
        )
        engine.create_session("session-3", ["question"])
        engine.checkpoint_session("session-3")
        store._connection.execute(
            "UPDATE research_checkpoints SET payload_json = ? WHERE session_id = ?",
            ('{"tampered":true}', "session-3"),
        )
        with pytest.raises(ValueError, match="digest"):
            store.get_checkpoint("session-3")


def test_scheduler_restore_marks_active_work_for_explicit_recovery():
    scheduler = AdaptiveResearchScheduler(max_parallel_tasks=1, cpu_units=2, memory_mb=512)
    scheduler.submit_many([
        ResearchTaskSpec(
            task_id="task-1", question_id="question-1", priority=0.8,
            estimated_cost=1, max_attempts=2,
        ),
    ])
    scheduler.schedule(available_budget=2)
    scheduler.start("task-1")

    restored = AdaptiveResearchScheduler.from_snapshot(scheduler.snapshot())
    assert restored.task_snapshot("task-1")["recovery_required"] is True
    with pytest.raises(ValueError, match="explicit recovery"):
        restored.start("task-1")

    recovered = restored.recover_interrupted(
        "task-1", actual_cost=0.1, reason="worker state must be reconciled", retryable=True,
    )
    assert recovered["status"] == "QUEUED"
    assert recovered["recovery_required"] is False


def test_learning_ledger_snapshot_round_trip_preserves_verified_outcome():
    ledger = ResearchLearningLedger(evidence_verifier=lambda _: True)
    forecast = ledger.register_forecast(
        forecast_id="forecast-1", session_id="session-4", candidate_id="candidate-1",
        question_id="question-1", action="EXPLORE",
        predicted_success_probability=0.7, baseline_success_probability=0.5,
        baseline_id="baseline-v1", predicted_cost=1,
        predicted_information_gain=0.6, predicted_uncertainty_reduction=0.5,
        predicted_feasibility=0.8, predicted_risk=0.2, forecasted_at=10,
    )
    evidence = {"measurement": 3}
    ledger.record_outcome(
        outcome_id="outcome-1", forecast_id=forecast["forecast_id"], status="SUCCESS",
        actual_cost=1, evidence_ref="artifact://evidence", evidence_source_id="fixture",
        evidence_payload=evidence, evidence_digest=canonical_digest(evidence),
        observed_at=20, actual_information_gain=0.5, actual_uncertainty_reduction=0.4,
    )
    snapshot = ledger.snapshot()
    restored = ResearchLearningLedger.from_snapshot(
        snapshot, evidence_verifier=lambda _: True,
    )
    assert restored.snapshot() == snapshot
    assert restored.report("session-4")["metrics"]["verified_outcome_count"] == 1


def test_approval_registry_restore_preserves_consumed_single_use_state():
    key = b"session-recovery-test-signing-key-at-least-32-bytes"
    def authorize(approver, digest):
        return approver == "reviewer-1" and digest == "a" * 64
    registry = ApprovalRegistry(
        signing_key=key, authorize_approver=authorize, clock=lambda: 1.0,
    )
    record = registry.issue(
        request_digest="a" * 64, approver_id="reviewer-1",
        reason="bounded test approval", expires_at=100, issued_at=1,
    )
    consumed = registry.consume(
        record["approval_id"], request_digest="a" * 64, now=2,
    )
    assert consumed["allowed"] is True

    restored = ApprovalRegistry.from_snapshot(
        registry.snapshot(), signing_key=key, authorize_approver=authorize,
        clock=lambda: 3.0,
    )
    denied = restored.consume(
        record["approval_id"], request_digest="a" * 64, now=3,
    )
    assert denied["allowed"] is False
    assert denied["decision"] == "APPROVAL_ALREADY_CONSUMED"


def test_orchestrator_restore_preserves_consumed_approval_without_reissuing(tmp_path):
    database = tmp_path / "approval-recovery.sqlite"
    key = b"approval-recovery-test-signing-key-at-least-32-bytes"
    def authorize(approver, digest):
        return approver == "reviewer-1" and digest == "b" * 64
    registry = ApprovalRegistry(
        signing_key=key, authorize_approver=authorize, clock=lambda: 1.0,
    )
    record = registry.issue(
        request_digest="b" * 64, approver_id="reviewer-1",
        reason="one-time execution approval", expires_at=100, issued_at=1,
    )
    registry.consume(record["approval_id"], request_digest="b" * 64, now=2)

    with ResearchStateStore(database) as store:
        first = OpenEndedResearchOrchestrator(
            _adapters(), total_budget=10, state_store=store, approval_registry=registry,
        )
        first.create_session("session-approval", ["question"])
        first.checkpoint_session("session-approval")

    with ResearchStateStore(database) as reopened:
        second = OpenEndedResearchOrchestrator(
            _adapters(), total_budget=10, state_store=reopened,
            approval_registry=registry,
        )
        second.restore_session("session-approval")
        denied = second.approval_registry.consume(
            record["approval_id"], request_digest="b" * 64, now=3,
        )
        assert denied["allowed"] is False
        assert denied["decision"] == "APPROVAL_ALREADY_CONSUMED"


def test_scheduler_restore_rejects_incomplete_active_reservation():
    scheduler = AdaptiveResearchScheduler(max_parallel_tasks=1, cpu_units=2, memory_mb=512)
    scheduler.submit_many([
        ResearchTaskSpec(
            task_id="task-2", question_id="question-2", priority=0.8,
            estimated_cost=1, max_attempts=2,
        ),
    ])
    scheduler.schedule(available_budget=2)
    snapshot = scheduler.snapshot()
    snapshot["tasks"][0]["reservation"] = {}
    with pytest.raises(ValueError, match="incomplete reservation"):
        AdaptiveResearchScheduler.from_snapshot(snapshot)


def test_learning_ledger_restore_rejects_tampered_forecast_digest():
    ledger = ResearchLearningLedger()
    ledger.register_forecast(
        forecast_id="forecast-tamper", session_id="session-tamper",
        candidate_id="candidate", question_id="question", action="EXPLORE",
        predicted_success_probability=0.6, baseline_success_probability=0.5,
        baseline_id="baseline", predicted_cost=1, predicted_information_gain=0.5,
        predicted_uncertainty_reduction=0.5, predicted_feasibility=0.8,
        predicted_risk=0.1, forecasted_at=10,
    )
    snapshot = ledger.snapshot()
    snapshot["forecasts"][0]["forecast_digest"] = "0" * 64
    with pytest.raises(ValueError, match="forecast snapshot digest"):
        ResearchLearningLedger.from_snapshot(snapshot)


def test_restore_does_not_call_adapters_until_explicit_run(tmp_path):
    database = tmp_path / "no-auto-dispatch.sqlite"
    calls = []

    def adapter(name, result):
        def invoke(_):
            calls.append(name)
            return result
        return invoke

    adapters = {
        "EXPLORE": adapter("EXPLORE", {"observed": True}),
        "GENERATE_HYPOTHESIS": adapter("GENERATE_HYPOTHESIS", {"hypotheses": []}),
        "FORM_COMPETING_THEORIES": adapter("FORM_COMPETING_THEORIES", {"theories": []}),
        "DESIGN_EXPERIMENT": adapter("DESIGN_EXPERIMENT", {"design": "bounded"}),
        "RUN_INTERNAL_EXPERIMENT": adapter("RUN_INTERNAL_EXPERIMENT", {"measurement": 1}),
        "INVESTIGATE_CONTRADICTION": adapter("INVESTIGATE_CONTRADICTION", {"findings": []}),
        "CROSS_DOMAIN_SEARCH": adapter("CROSS_DOMAIN_SEARCH", {"matches": []}),
        "REVISE_HYPOTHESIS": adapter("REVISE_HYPOTHESIS", {"revision": "none"}),
    }
    with ResearchStateStore(database) as store:
        first = OpenEndedResearchOrchestrator(
            adapters, total_budget=10, state_store=store,
        )
        first.create_session("session-no-auto", ["question"])
        first.checkpoint_session("session-no-auto")

    with ResearchStateStore(database) as reopened:
        second = OpenEndedResearchOrchestrator(
            adapters, total_budget=10, state_store=reopened,
        )
        second.restore_session("session-no-auto")
        assert calls == []
        second.run("session-no-auto", max_cycles=1)
        assert calls


def test_checkpoint_stores_only_external_approval_registry_digest(tmp_path):
    database = tmp_path / "approval-binding.sqlite"
    key = b"external-approval-binding-key-at-least-32-bytes"
    registry = ApprovalRegistry(
        signing_key=key, authorize_approver=lambda actor, digest: True,
        clock=lambda: 10.0,
    )
    record = registry.issue(
        request_digest="c" * 64, approver_id="reviewer",
        reason="external approval fixture", issued_at=1, expires_at=100,
    )
    with ResearchStateStore(database) as store:
        engine = OpenEndedResearchOrchestrator(
            _adapters(), total_budget=10, state_store=store,
            approval_registry=registry,
        )
        engine.create_session("session-approval-binding", ["question"])
        engine.checkpoint_session("session-approval-binding")
        checkpoint = store.get_checkpoint("session-approval-binding")
        binding = checkpoint["approval_registry"]
        assert binding["schema"] == "imia.external-approval-registry-binding.v1"
        assert binding["state_digest"] == canonical_digest(registry.snapshot())
        assert "records" not in binding
        assert record["signature"] not in str(checkpoint)


def test_restore_rejects_stale_external_approval_registry_state(tmp_path):
    database = tmp_path / "stale-approval-binding.sqlite"
    registry = ApprovalRegistry(
        signing_key=b"stale-external-approval-key-at-least-32-bytes",
        authorize_approver=lambda actor, digest: True,
        clock=lambda: 10.0,
    )
    with ResearchStateStore(database) as store:
        engine = OpenEndedResearchOrchestrator(
            _adapters(), total_budget=10, state_store=store,
            approval_registry=registry,
        )
        engine.create_session("session-stale-approval", ["question"])
        engine.checkpoint_session("session-stale-approval")
        registry.issue(
            request_digest="d" * 64, approver_id="reviewer",
            reason="issued after checkpoint", issued_at=2, expires_at=100,
        )

    with ResearchStateStore(database) as reopened:
        restored = OpenEndedResearchOrchestrator(
            _adapters(), total_budget=10, state_store=reopened,
            approval_registry=registry,
        )
        with pytest.raises(ValueError, match="does not match checkpoint"):
            restored.restore_session("session-stale-approval")
        assert len(registry.snapshot()["records"]) == 1


def test_restore_requires_host_supplied_external_approval_registry(tmp_path):
    database = tmp_path / "missing-external-approval-service.sqlite"
    registry = ApprovalRegistry(
        signing_key=b"missing-external-service-key-at-least-32-bytes",
        authorize_approver=lambda actor, digest: True,
        clock=lambda: 10.0,
    )
    with ResearchStateStore(database) as store:
        engine = OpenEndedResearchOrchestrator(
            _adapters(), total_budget=10, state_store=store,
            approval_registry=registry,
        )
        engine.create_session("session-missing-external", ["question"])
        engine.checkpoint_session("session-missing-external")

    with ResearchStateStore(database) as reopened:
        restored = OpenEndedResearchOrchestrator(
            _adapters(), total_budget=10, state_store=reopened,
        )
        with pytest.raises(ValueError, match="external approval registry must be supplied"):
            restored.restore_session("session-missing-external")
        assert restored.sessions == {}


def _record_learning_fixture(engine, session_id):
    engine.create_session(session_id, ["question"])
    engine.register_research_forecast(
        session_id, forecast_id=f"{session_id}-forecast",
        candidate_id="candidate-1", question_id="question-1", action="EXPLORE",
        predicted_success_probability=0.7, baseline_success_probability=0.5,
        baseline_id="baseline-v1", predicted_cost=1,
        predicted_information_gain=0.6, predicted_uncertainty_reduction=0.5,
        predicted_feasibility=0.8, predicted_risk=0.2, forecasted_at=10,
    )
    evidence = {"authenticated": True, "measurement": 7}
    engine.record_research_outcome(
        session_id, outcome_id=f"{session_id}-outcome",
        forecast_id=f"{session_id}-forecast", status="SUCCESS", actual_cost=1,
        evidence_ref="artifact://measurement-7", evidence_source_id="fixture-source",
        evidence_payload=evidence, evidence_digest=canonical_digest(evidence),
        observed_at=20, actual_information_gain=0.5,
        actual_uncertainty_reduction=0.4,
    )
    return evidence


def test_restore_reverifies_persisted_evidence_with_current_verifier():
    original = ResearchLearningLedger(evidence_verifier=lambda _: True)
    forecast = original.register_forecast(
        forecast_id="forecast-reverify", session_id="session-reverify",
        candidate_id="candidate", question_id="question", action="EXPLORE",
        predicted_success_probability=0.7, baseline_success_probability=0.5,
        baseline_id="baseline", predicted_cost=1, predicted_information_gain=0.6,
        predicted_uncertainty_reduction=0.5, predicted_feasibility=0.8,
        predicted_risk=0.2, forecasted_at=10,
    )
    evidence = {"authenticated": True, "measurement": 11}
    original.record_outcome(
        outcome_id="outcome-reverify", forecast_id=forecast["forecast_id"],
        status="SUCCESS", actual_cost=1, evidence_ref="artifact://11",
        evidence_source_id="fixture", evidence_payload=evidence,
        evidence_digest=canonical_digest(evidence), observed_at=20,
        actual_information_gain=0.5, actual_uncertainty_reduction=0.4,
    )
    calls = []
    restored = ResearchLearningLedger.from_snapshot(
        original.snapshot(),
        evidence_verifier=lambda request: calls.append(request) or False,
    )
    outcome = restored.outcomes["forecast-reverify"]
    assert len(calls) == 1
    assert calls[0]["evidence_payload"] == evidence
    assert outcome.evidence_verified is False
    assert outcome.evidence_verification_status == "REJECTED"
    assert restored.report("session-reverify")["metrics"]["verified_outcome_count"] == 0


def test_restore_without_evidence_verifier_suspends_previously_verified_outcomes():
    original = ResearchLearningLedger(evidence_verifier=lambda _: True)
    forecast = original.register_forecast(
        forecast_id="forecast-no-verifier", session_id="session-no-verifier",
        candidate_id="candidate", question_id="question", action="EXPLORE",
        predicted_success_probability=0.7, baseline_success_probability=0.5,
        baseline_id="baseline", predicted_cost=1, predicted_information_gain=0.6,
        predicted_uncertainty_reduction=0.5, predicted_feasibility=0.8,
        predicted_risk=0.2, forecasted_at=10,
    )
    evidence = {"authenticated": True}
    original.record_outcome(
        outcome_id="outcome-no-verifier", forecast_id=forecast["forecast_id"],
        status="SUCCESS", actual_cost=1, evidence_ref="artifact://evidence",
        evidence_source_id="fixture", evidence_payload=evidence,
        evidence_digest=canonical_digest(evidence), observed_at=20,
        actual_information_gain=0.5, actual_uncertainty_reduction=0.4,
    )
    restored = ResearchLearningLedger.from_snapshot(original.snapshot())
    outcome = restored.outcomes["forecast-no-verifier"]
    assert outcome.evidence_verified is False
    assert outcome.evidence_verification_status == "RESTORE_REVERIFY_REQUIRED"
    assert restored.report("session-no-verifier")["metrics"]["verified_outcome_count"] == 0


def test_restore_rejects_substituted_evidence_artifact_with_same_artifact_count(tmp_path):
    database = tmp_path / "substituted-evidence-artifact.sqlite"
    with ResearchStateStore(database) as store:
        engine = OpenEndedResearchOrchestrator(
            _adapters(), total_budget=10, state_store=store,
            evidence_verifier=lambda request: True,
        )
        _record_learning_fixture(engine, "session-artifact-binding")
        engine.checkpoint_session("session-artifact-binding")
        store._connection.execute(
            "DELETE FROM research_artifacts WHERE session_id = ? AND artifact_id = ?",
            ("session-artifact-binding", "outcome-evidence:session-artifact-binding-outcome"),
        )
        store.put_artifact(
            "session-artifact-binding", "replacement-artifact",
            "UNRELATED", {"replacement": True},
        )
        assert store.snapshot("session-artifact-binding")["artifact_count"] == 3

    with ResearchStateStore(database) as reopened:
        restored = OpenEndedResearchOrchestrator(
            _adapters(), total_budget=10, state_store=reopened,
            evidence_verifier=lambda request: True,
        )
        with pytest.raises(ValueError, match="outcome-evidence"):
            restored.restore_session("session-artifact-binding")


def test_restore_suspends_approved_priority_when_evidence_cannot_be_reverified(tmp_path):
    database = tmp_path / "suspended-priority.sqlite"
    approval = ApprovalRegistry(
        signing_key=b"suspended-priority-approval-key-at-least-32-bytes",
        authorize_approver=lambda actor, digest: actor == "human:research-chair",
        clock=lambda: 300.0,
    )
    with ResearchStateStore(database) as store:
        engine = OpenEndedResearchOrchestrator(
            _adapters(), total_budget=10, state_store=store,
            evidence_verifier=lambda request: True,
            approval_registry=approval,
        )
        engine.create_session("session-priority", ["question"])
        for index, status in enumerate(("SUCCESS", "FAILURE", "SUCCESS")):
            forecast_id = f"priority-forecast-{index}"
            engine.register_research_forecast(
                "session-priority", forecast_id=forecast_id,
                candidate_id=f"candidate-{index}", question_id=f"question-{index}",
                action="EXPLORE", predicted_success_probability=0.7,
                baseline_success_probability=0.5, baseline_id="baseline-v1",
                predicted_cost=1, predicted_information_gain=0.6,
                predicted_uncertainty_reduction=0.5, predicted_feasibility=0.8,
                predicted_risk=0.2, forecasted_at=100,
            )
            evidence = {"authenticated": True, "index": index}
            engine.record_research_outcome(
                "session-priority", outcome_id=f"priority-outcome-{index}",
                forecast_id=forecast_id, status=status, actual_cost=1,
                evidence_ref=f"artifact://priority-{index}",
                evidence_source_id="fixture", evidence_payload=evidence,
                evidence_digest=canonical_digest(evidence), observed_at=200,
                actual_information_gain=0.5, actual_uncertainty_reduction=0.4,
            )
        reason = "Evidence-verified outcomes support bounded priority review."
        envelope = engine.build_priority_review_envelope(
            "session-priority", "EXPLORE", 0.2, reason=reason,
        )
        record = approval.issue(
            request_digest=envelope["request_digest"],
            approver_id="human:research-chair",
            reason="Approve bounded research priority adjustment",
            expires_at=400,
        )
        engine.apply_priority_review(
            "session-priority", "EXPLORE", 0.2,
            reason=reason, approval_record_id=record["approval_id"],
        )
        engine.checkpoint_session("session-priority")

    with ResearchStateStore(database) as reopened:
        restored = OpenEndedResearchOrchestrator(
            _adapters(), total_budget=10, state_store=reopened,
            approval_registry=approval,
        )
        restored.restore_session("session-priority")
        report = restored.research_learning_report("session-priority")
        assert report["priority_overrides"] == {}
        assert report["suspended_priority_overrides"]["EXPLORE"] == 0.2
        assert restored.learning_ledger.priority_overrides_for_session(
            "session-priority"
        ) == {}
        assert all(
            not item.evidence_verified
            for item in restored.learning_ledger.outcomes.values()
        )


def test_restoring_multiple_sessions_preserves_each_sessions_learning_ledger(tmp_path):
    database = tmp_path / "multi-session-learning.sqlite"
    with ResearchStateStore(database) as store:
        first = OpenEndedResearchOrchestrator(
            _adapters(), total_budget=10, state_store=store,
            evidence_verifier=lambda request: True,
        )
        for session_id in ("session-a", "session-b"):
            _record_learning_fixture(first, session_id)
            first.checkpoint_session(session_id)
            checkpoint = store.get_checkpoint(session_id)
            assert [
                item["session_id"]
                for item in checkpoint["learning_ledger"]["forecasts"]
            ] == [session_id]

    with ResearchStateStore(database) as reopened:
        second = OpenEndedResearchOrchestrator(
            _adapters(), total_budget=10, state_store=reopened,
            evidence_verifier=lambda request: True,
        )
        second.restore_session("session-a")
        assert set(second.learning_ledger.forecasts) == {"session-a-forecast"}
        second.restore_session("session-b")
        assert set(second.learning_ledger.forecasts) == {
            "session-a-forecast", "session-b-forecast",
        }
        assert set(second.learning_ledger.outcomes) == {
            "session-a-forecast", "session-b-forecast",
        }
        assert second.research_learning_report("session-a")["metrics"]["verified_outcome_count"] == 1
        assert second.research_learning_report("session-b")["metrics"]["verified_outcome_count"] == 1
