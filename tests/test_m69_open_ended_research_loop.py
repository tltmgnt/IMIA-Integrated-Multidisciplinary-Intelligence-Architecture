import pytest

from m69_open_ended_research_loop import (
    LoopPolicy, OpenEndedResearchLoop, ResearchLoopError, STAGES,
)


def runner_factory(status="INCONCLUSIVE", units=1):
    calls = []
    def runner(stage, context):
        calls.append(stage)
        output = {"result": {"stage": stage, "prior": context.get("question")}, "execution_units": units}
        if stage == "QUESTION":
            output["result"] = {"question": "test a proposed effect"}
        if stage == "EVIDENCE_REVIEW":
            output["evidence_status"] = status
        return output
    return runner, calls


def test_runs_complete_cycle_and_stops_at_cycle_limit():
    loop = OpenEndedResearchLoop()
    loop.create("c1")
    runner, calls = runner_factory()
    result = loop.run("c1", runner, LoopPolicy(max_cycles=2, max_execution_units=20, max_stage_calls=20))
    assert result["status"] == "STOPPED"
    assert result["stop_reason"] == "MAX_CYCLES"
    assert result["cycles"] == 2
    assert calls == list(STAGES) * 2
    assert len(loop.history("c1")) == 10


def test_terminal_evidence_stops_early_without_claim_promotion():
    loop = OpenEndedResearchLoop()
    loop.create("c2")
    runner, calls = runner_factory("SUPPORTED_IN_TESTED_CONDITIONS")
    result = loop.run("c2", runner, LoopPolicy(max_cycles=5, max_execution_units=20, max_stage_calls=20))
    assert result["stop_reason"] == "EVIDENCE_RESOLVED"
    assert result["evidence_status"] == "SUPPORTED_IN_TESTED_CONDITIONS"
    assert len(calls) == len(STAGES)


def test_budget_stops_between_stages():
    loop = OpenEndedResearchLoop()
    loop.create("c3")
    runner, calls = runner_factory(units=2)
    result = loop.run("c3", runner, LoopPolicy(max_cycles=3, max_execution_units=3, max_stage_calls=10))
    assert result["stop_reason"] == "BUDGET_EXHAUSTED"
    assert result["execution_units"] == 4
    assert len(calls) == 2


def test_runner_failure_is_recorded_and_stops():
    loop = OpenEndedResearchLoop()
    loop.create("c4")
    def broken(stage, context):
        raise RuntimeError("adapter unavailable")
    result = loop.run("c4", broken)
    assert result["stop_reason"] == "RUNNER_ERROR"
    assert loop.history("c4")[0]["status"] == "FAILED"


def test_invalid_evidence_status_fails_closed():
    loop = OpenEndedResearchLoop()
    loop.create("c5")
    def invalid(stage, context):
        value = {"result": {}, "execution_units": 0}
        if stage == "EVIDENCE_REVIEW":
            value["evidence_status"] = "PROVEN"
        return value
    result = loop.run("c5", invalid)
    assert result["stop_reason"] == "RUNNER_ERROR"


def test_invalid_budget_and_unknown_campaign():
    loop = OpenEndedResearchLoop()
    loop.create("c6")
    with pytest.raises(ResearchLoopError):
        loop.run("c6", lambda s, c: {}, LoopPolicy(max_cycles=0))
    with pytest.raises(ResearchLoopError):
        loop.get("missing")


def test_rejects_non_json_stage_result():
    loop = OpenEndedResearchLoop()
    loop.create("c7")
    def invalid(stage, context):
        return {"result": object(), "execution_units": 0}
    result = loop.run("c7", invalid)
    assert result["stop_reason"] == "RUNNER_ERROR"
