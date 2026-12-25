import sqlite3

import pytest

from imia.open_ended_research_orchestrator import OpenEndedResearchOrchestrator
from imia.research_event_store import ResearchEventIntegrityError, ResearchEventStore
from imia.research_learning import ResearchLearningLedger, canonical_digest
from imia.research_session_recovery import ResearchSessionRecovery


def _learning_ledger():
    ledger = ResearchLearningLedger(evidence_verifier=lambda _: True)
    ledger.register_forecast(
        forecast_id="f1", session_id="recover-ledger", candidate_id="c1",
        question_id="Q1", action="EXPLORE",
        predicted_success_probability=0.8, baseline_success_probability=0.5,
        baseline_id="baseline-v1", predicted_cost=2,
        predicted_information_gain=0.7, predicted_uncertainty_reduction=0.6,
        predicted_feasibility=0.8, predicted_risk=0.2, forecasted_at=10,
    )
    evidence = {"measurement": 0.6, "source": "test"}
    ledger.record_outcome(
        outcome_id="o1", forecast_id="f1", status="SUCCESS", actual_cost=2,
        actual_information_gain=0.6, actual_uncertainty_reduction=0.5,
        evidence_ref="artifact://evidence", evidence_source_id="test-source",
        evidence_payload=evidence, evidence_digest=canonical_digest(evidence),
        observed_at=20,
    )
    return ledger


def test_learning_ledger_checkpoint_restores_with_evidence_revalidation(tmp_path):
    database = tmp_path / "bundle.sqlite3"
    store = ResearchEventStore(database)
    first = OpenEndedResearchOrchestrator({}, event_store=store)
    first.create_session("recover-ledger", ["Q1"])
    ledger = _learning_ledger()
    recovery = ResearchSessionRecovery(store)
    checkpoint = recovery.checkpoint(first, "recover-ledger", learning_ledger=ledger)
    assert checkpoint["learning_ledger_checkpointed"] is True

    dispatched = []
    second = OpenEndedResearchOrchestrator(
        {"EXPLORE": lambda context: dispatched.append(context["question"])},
        event_store=ResearchEventStore(database),
    )
    verification_requests = []
    restored = ResearchSessionRecovery(second.event_store).restore(
        second, "recover-ledger",
        evidence_verifier=lambda request: verification_requests.append(request) or True,
    )
    assert restored["restored"] is True
    assert restored["learning_ledger_restored"] is True
    assert restored["learning_ledger"].report("recover-ledger")["metrics"]["verified_outcome_count"] == 1
    assert len(verification_requests) == 1
    assert verification_requests[0]["evidence_payload"] == {
        "measurement": 0.6, "source": "test",
    }
    assert dispatched == []
    assert restored["adapters_dispatched"] is False
    assert restored["external_effects_replayed"] is False


def test_learning_ledger_checkpoint_without_verifier_downgrades_evidence(tmp_path):
    database = tmp_path / "no-verifier.sqlite3"
    store = ResearchEventStore(database)
    first = OpenEndedResearchOrchestrator({}, event_store=store)
    first.create_session("recover-ledger", ["Q1"])
    recovery = ResearchSessionRecovery(store)
    recovery.checkpoint(first, "recover-ledger", learning_ledger=_learning_ledger())
    second = OpenEndedResearchOrchestrator({}, event_store=ResearchEventStore(database))
    restored = ResearchSessionRecovery(second.event_store).restore(second, "recover-ledger")
    assert restored["learning_ledger_restored"] is True
    assert restored["learning_ledger"].report("recover-ledger")["metrics"]["verified_outcome_count"] == 0


def test_learning_ledger_checkpoint_tampering_fails_before_session_is_installed(tmp_path):
    database = tmp_path / "tamper-ledger.sqlite3"
    store = ResearchEventStore(database)
    first = OpenEndedResearchOrchestrator({}, event_store=store)
    first.create_session("recover-ledger", ["Q1"])
    ResearchSessionRecovery(store).checkpoint(
        first, "recover-ledger", learning_ledger=_learning_ledger(),
    )
    with sqlite3.connect(database) as connection:
        connection.execute(
            "UPDATE research_learning_checkpoints SET snapshot_json = ? WHERE session_id = ?",
            ('{"schema":"tampered"}', "recover-ledger"),
        )
    second = OpenEndedResearchOrchestrator({}, event_store=ResearchEventStore(database))
    with pytest.raises(ResearchEventIntegrityError, match="digest"):
        ResearchSessionRecovery(second.event_store).restore(second, "recover-ledger")
    assert "recover-ledger" not in second.sessions


def test_checkpoint_without_ledger_removes_previous_learning_snapshot(tmp_path):
    database = tmp_path / "remove-ledger.sqlite3"
    store = ResearchEventStore(database)
    first = OpenEndedResearchOrchestrator({}, event_store=store)
    first.create_session("recover-ledger", ["Q1"])
    recovery = ResearchSessionRecovery(store)
    recovery.checkpoint(first, "recover-ledger", learning_ledger=_learning_ledger())
    recovery.checkpoint(first, "recover-ledger")
    second = OpenEndedResearchOrchestrator({}, event_store=ResearchEventStore(database))
    restored = ResearchSessionRecovery(second.event_store).restore(second, "recover-ledger")
    assert restored["learning_ledger_restored"] is False
