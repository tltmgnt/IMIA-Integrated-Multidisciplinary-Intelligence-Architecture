import pytest

from m63_research_campaign_orchestrator import (
    CampaignPolicy,
    Finding,
    ResearchCampaignOrchestrator,
)


def findings():
    return [
        Finding("f1", "M62", "generalization_failure", "Large error in held-out domain", ("p1",)),
        Finding("f2", "M61", "adversarial_failure", "Implementation disagreement", ("p2",)),
        Finding("f3", "M62", "discrepancy", "Unexplained condition effect", ("p3",)),
        Finding("f4", "M60", "informational", "No actionable failure", ()),
    ]


def test_prioritizes_adversarial_then_generalization():
    engine = ResearchCampaignOrchestrator()
    tasks = engine.plan("cycle-a", findings())
    assert [t.finding_id for t in tasks] == ["f2", "f1", "f3"]
    assert tasks[0].priority > tasks[1].priority


def test_policy_caps_planned_tasks_and_execution_budget():
    engine = ResearchCampaignOrchestrator()
    policy = CampaignPolicy(max_tasks=3, max_execution_units=1)
    result = engine.run("cycle-b", findings(), runner=lambda task: {"ok": True}, policy=policy)
    assert result.planned_tasks == 3
    assert result.attempted_tasks == 1
    assert result.status == "BUDGET_EXHAUSTED"
    assert result.remaining_budget == 0


def test_planning_does_not_execute_runner():
    engine = ResearchCampaignOrchestrator()
    called = []
    result = engine.run("cycle-c", findings(), runner=None)
    assert result.status == "PLANNED"
    assert result.attempted_tasks == 0
    assert called == []


def test_records_runner_errors_and_continues_by_default():
    engine = ResearchCampaignOrchestrator()
    calls = []
    def runner(task):
        calls.append(task.task_id)
        if len(calls) == 1:
            raise RuntimeError("controlled failure")
        return {"artifact": "result.json"}
    result = engine.run("cycle-d", findings(), runner=runner)
    assert result.failed_tasks == 1
    assert result.completed_tasks == 2
    assert result.status == "PARTIAL"
    assert result.task_results[0]["error"].startswith("RuntimeError")


def test_stop_on_error_policy():
    engine = ResearchCampaignOrchestrator()
    result = engine.run(
        "cycle-e", findings(), runner=lambda task: (_ for _ in ()).throw(ValueError("stop")),
        policy=CampaignPolicy(stop_on_runner_error=True),
    )
    assert result.attempted_tasks == 1
    assert result.failed_tasks == 1


def test_rejects_duplicate_finding_ids():
    engine = ResearchCampaignOrchestrator()
    duplicate = [findings()[0], findings()[0]]
    with pytest.raises(ValueError, match="unique"):
        engine.plan("cycle-f", duplicate)


def test_rejects_invalid_budget():
    engine = ResearchCampaignOrchestrator()
    with pytest.raises(ValueError, match="non-negative"):
        engine.plan("cycle-g", findings(), CampaignPolicy(max_tasks=-1))


def test_persists_inputs_and_runner_outputs(tmp_path):
    engine = ResearchCampaignOrchestrator(tmp_path / "m63.sqlite")
    engine.run("cycle-h", findings(), runner=lambda task: {"task": task.task_id})
    history = engine.history()
    assert len(history) == 1
    assert history[0]["findings"][0]["finding_id"] == "f1"
    assert history[0]["result"]["completed_tasks"] == 3
    assert history[0]["result"]["task_results"][0]["output"]["task"].endswith("001")


def test_non_json_runner_output_is_recorded_as_failure():
    engine = ResearchCampaignOrchestrator()
    result = engine.run("cycle-i", findings(), runner=lambda task: {"bad": object()})
    assert result.failed_tasks == 3
    assert result.status == "FAILED"
