import pytest

from imia.open_ended_research_orchestrator import OpenEndedResearchOrchestrator
from imia.research_state_store import (
    ZERO_DIGEST,
    ResearchStateStore,
    canonical_digest,
)


def event(sequence, event_type, payload, previous_digest):
    value = {
        "sequence": sequence,
        "event_type": event_type,
        "payload": payload,
        "previous_digest": previous_digest,
    }
    value["event_digest"] = canonical_digest(value)
    return value


def test_event_chain_persists_across_store_reopen(tmp_path):
    database = tmp_path / "research-state.sqlite"
    first = event(0, "SESSION_CREATED", {"seed": "question"}, ZERO_DIGEST)
    second = event(1, "ACTION_EXECUTED", {"action": "EXPLORE"}, first["event_digest"])

    with ResearchStateStore(database) as store:
        assert store.append_event("session-1", first)["stored"] is True
        assert store.append_event("session-1", first)["decision"] == "ALREADY_STORED"
        assert store.append_event("session-1", second)["stored"] is True
        assert store.verify_session("session-1")["audit_valid"] is True

    with ResearchStateStore(database) as reopened:
        result = reopened.snapshot("session-1")
        assert result["audit_valid"] is True
        assert result["event_count"] == 2
        assert result["storage_engine"] == "SQLITE_WAL"
        assert reopened.events("session-1")[1]["event_type"] == "ACTION_EXECUTED"


def test_event_chain_rejects_gaps_conflicts_and_tampering(tmp_path):
    database = tmp_path / "research-state.sqlite"
    first = event(0, "SESSION_CREATED", {}, ZERO_DIGEST)
    with ResearchStateStore(database) as store:
        with pytest.raises(ValueError, match="contiguous"):
            store.append_event("session-1", event(1, "GAP", {}, first["event_digest"]))
        store.append_event("session-1", first)
        with pytest.raises(ValueError, match="conflicting event reuse"):
            store.append_event("session-1", event(0, "SESSION_CREATED", {"changed": True}, ZERO_DIGEST))
        store._connection.execute(
            "UPDATE research_events SET payload_json = ? WHERE session_id = ? AND sequence = 0",
            ('{"tampered":true}', "session-1"),
        )
        assert store.verify_session("session-1")["audit_valid"] is False
        with pytest.raises(ValueError, match="audit is invalid"):
            store.append_event(
                "session-1",
                event(1, "SHOULD_NOT_APPEND", {}, first["event_digest"]),
            )


def test_event_rejects_invalid_digest_and_noncanonical_payload(tmp_path):
    with ResearchStateStore(tmp_path / "research-state.sqlite") as store:
        bad = event(0, "SESSION_CREATED", {"ok": True}, ZERO_DIGEST)
        bad["event_digest"] = "0" * 64
        with pytest.raises(ValueError, match="does not match"):
            store.append_event("session-1", bad)
        bad = {
            "sequence": 0, "event_type": "SESSION_CREATED",
            "payload": {"ok": float("nan")},
            "previous_digest": ZERO_DIGEST, "event_digest": "0" * 64,
        }
        with pytest.raises(ValueError, match="finite canonical JSON"):
            store.append_event("session-1", bad)


def test_artifact_store_is_immutable_idempotent_and_verifiable(tmp_path):
    database = tmp_path / "research-state.sqlite"
    with ResearchStateStore(database) as store:
        result = store.put_artifact("s-1", "artifact-1", "EXPERIMENT_RESULT", {"value": 3})
        assert result["stored"] is True
        assert store.put_artifact(
            "s-1", "artifact-1", "EXPERIMENT_RESULT", {"value": 3}
        )["decision"] == "ALREADY_STORED"
        with pytest.raises(ValueError, match="immutable"):
            store.put_artifact("s-1", "artifact-1", "EXPERIMENT_RESULT", {"value": 4})
        assert store.verify_session("s-1")["artifact_count"] == 1
        store._connection.execute(
            "UPDATE research_artifacts SET artifact_type = ? "
            "WHERE session_id = ? AND artifact_id = ?",
            ("TAMPERED_TYPE", "s-1", "artifact-1"),
        )
        verification = store.verify_session("s-1")
        assert verification["audit_valid"] is False
        assert "artifact digest mismatch: artifact-1" in verification["errors"]
        with pytest.raises(ValueError, match="audit is invalid"):
            store.put_artifact("s-1", "artifact-2", "RESULT", {"new": True})


def test_orchestrator_persists_events_results_and_learning_artifacts(tmp_path):
    database = tmp_path / "orchestrator.sqlite"
    adapters = {
        "EXPLORE": lambda _: {"observed": True},
        "GENERATE_HYPOTHESIS": lambda _: {"hypotheses": []},
        "FORM_COMPETING_THEORIES": lambda _: {"theories": []},
        "DESIGN_EXPERIMENT": lambda _: {"design": "bounded fixture"},
        "RUN_INTERNAL_EXPERIMENT": lambda _: {"measurement": 7},
        "INVESTIGATE_CONTRADICTION": lambda _: {"findings": []},
        "CROSS_DOMAIN_SEARCH": lambda _: {"matches": []},
        "REVISE_HYPOTHESIS": lambda _: {"revision": "none"},
    }
    with ResearchStateStore(database) as store:
        engine = OpenEndedResearchOrchestrator(
            adapters, total_budget=10, state_store=store,
        )
        engine.create_session("session-1", ["question"])
        snapshot = engine.run("session-1", max_cycles=1)
        assert snapshot["durable_state"]["audit_valid"] is True
        assert snapshot["durable_state"]["artifact_count"] >= 1

        forecast = engine.register_research_forecast(
            "session-1", forecast_id="f-1", candidate_id="c-1",
            question_id="q-1", action="EXPLORE",
            predicted_success_probability=0.6, baseline_success_probability=0.5,
            baseline_id="baseline-v1", predicted_cost=1,
            predicted_information_gain=0.5, predicted_uncertainty_reduction=0.4,
            predicted_feasibility=0.8, predicted_risk=0.2, forecasted_at=100,
        )["forecast"]
        evidence = {"status": "FAILURE", "measurement": 7}
        engine.record_research_outcome(
            "session-1", outcome_id="o-1", forecast_id=forecast["forecast_id"],
            status="FAILURE", actual_cost=1,
            actual_information_gain=0.1, actual_uncertainty_reduction=0.2,
            evidence_ref="artifact://failure", evidence_source_id="fixture",
            evidence_payload=evidence, evidence_digest=canonical_digest(evidence),
            observed_at=200,
        )
        final = store.snapshot("session-1")
        assert final["audit_valid"] is True
        assert final["event_count"] == len(engine.sessions["session-1"].events)
        artifacts = store.artifacts("session-1")
        assert {item["artifact_type"] for item in artifacts} >= {
            "EXPERIMENT_RESULT", "RESEARCH_FORECAST", "RESEARCH_OUTCOME",
        }

    with ResearchStateStore(database) as reopened:
        result = reopened.verify_session("session-1")
        assert result["audit_valid"] is True
        assert result["event_count"] > 0
        assert result["artifact_count"] >= 3


def test_orchestrator_rejects_wrong_state_store_type():
    with pytest.raises(TypeError, match="state_store"):
        OpenEndedResearchOrchestrator({}, state_store=object())
