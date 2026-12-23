import pytest

from imia.campaign_continuation import (
    reconcile_campaign_execution, resolve_interrupted_task,
)
from imia.research_campaign import execute_next
from test_campaign_recovery import sample_campaign


def running_snapshot(campaign, *, include_result=False):
    payload = campaign.to_dict()
    payload["plan"]["tasks"][0]["status"] = "RUNNING"
    payload["plan"]["reserved"] = campaign.plan.tasks[0].estimated_cost
    if include_result:
        executed, result = execute_next(campaign)
        payload["results"] = [result]
        payload["plan"]["spent"] = 0.0
    from imia.campaign_recovery import restore_campaign
    restored, report = restore_campaign(payload)
    assert report.recoverable
    return restored


def test_interrupted_task_without_result_requires_operator_decision():
    campaign = running_snapshot(sample_campaign())
    report = reconcile_campaign_execution(campaign)
    assert report.operator_decision_task_ids == ("t1",)
    assert report.tasks[0].disposition == "INTERRUPTED_WITHOUT_RETAINED_RESULT"
    assert report.automatic_changes is False
    assert report.execution_started is False


def test_retained_result_with_running_status_requires_commit_decision():
    campaign = running_snapshot(sample_campaign(), include_result=True)
    report = reconcile_campaign_execution(campaign)
    assert report.tasks[0].disposition == "RESULT_RETAINED_STATUS_UNCOMMITTED"
    assert report.operator_decision_task_ids == ("t1",)


def test_confirm_not_executed_requeues_without_execution():
    campaign = running_snapshot(sample_campaign())
    revised = resolve_interrupted_task(
        campaign, "t1", decision="CONFIRM_NOT_EXECUTED", decided_by="operator",
    )
    assert revised.plan.tasks[0].status == "QUEUED"
    assert revised.plan.reserved == 0
    assert revised.events[-1].details["experiments_rerun"] is False


def test_confirm_retained_result_commits_terminal_status_without_rerun():
    campaign = running_snapshot(sample_campaign(), include_result=True)
    result = campaign.results[0]
    revised = resolve_interrupted_task(
        campaign, "t1", decision="CONFIRM_RETAINED_RESULT",
        decided_by="operator", actual_cost=1.0,
    )
    expected = "COMPLETED" if result["outcome"].startswith("REPRODUCED_") else "FAILED"
    assert revised.plan.tasks[0].status == expected
    assert revised.plan.reserved == 0
    assert revised.plan.spent == 1.0
    assert revised.events[-1].details["experiments_rerun"] is False


def test_cannot_confirm_not_executed_when_result_is_retained():
    campaign = running_snapshot(sample_campaign(), include_result=True)
    with pytest.raises(ValueError, match="retained result"):
        resolve_interrupted_task(
            campaign, "t1", decision="CONFIRM_NOT_EXECUTED", decided_by="operator",
        )


def test_mark_blocked_quarantines_without_claiming_execution_state():
    campaign = running_snapshot(sample_campaign())
    revised = resolve_interrupted_task(
        campaign, "t1", decision="MARK_BLOCKED", decided_by="operator",
        note="External execution state could not be established.",
    )
    assert revised.plan.tasks[0].status == "BLOCKED"
    assert revised.plan.reserved == 0


def test_duplicate_execution_result_is_flagged_and_not_resolvable_automatically():
    campaign = running_snapshot(sample_campaign(), include_result=True)
    from dataclasses import replace
    duplicate = replace(campaign, results=campaign.results + campaign.results)
    report = reconcile_campaign_execution(duplicate)
    assert report.duplicate_execution_risk_task_ids == ("t1",)
    with pytest.raises(ValueError, match="multiple retained results"):
        resolve_interrupted_task(
            duplicate, "t1", decision="CONFIRM_RETAINED_RESULT",
            decided_by="operator", actual_cost=1.0,
        )


def test_campaign_execution_refuses_task_with_existing_retained_result():
    from dataclasses import replace
    from imia.research_campaign import execute_next

    campaign, _ = execute_next(sample_campaign())
    task = replace(campaign.plan.tasks[0], status="QUEUED")
    plan = replace(campaign.plan, tasks=(task,))
    queued = replace(campaign, plan=plan)
    before = queued
    after, decision = execute_next(queued)
    assert decision["decision"] == "DUPLICATE_EXECUTION_PREVENTED"
    assert decision["execution_started"] is False
    assert after == before
