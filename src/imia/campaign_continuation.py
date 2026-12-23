"""Evidence reconciliation and operator-authorized continuation of campaigns.

This module inspects persisted task states against retained campaign results.
It never infers that an interrupted external process did or did not execute.
Ambiguous cases require an explicit operator decision.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, replace
import math
from typing import Any

from imia.adaptive_research import ResearchPlan, ResearchTask
from imia.research_campaign import ResearchCampaign, _checked, _event

RECONCILIATION_SCHEMA = "imia.campaign-execution-reconciliation.v1"
TERMINAL_SUCCESS = frozenset({"REPRODUCED_FEASIBLE_CANDIDATE", "REPRODUCED_NO_FEASIBLE_CANDIDATE"})
TERMINAL_FAILURE = frozenset({"EXECUTION_FAILED", "REPLAY_INVALID", "REPLAY_DIVERGED"})


@dataclass(frozen=True)
class TaskReconciliation:
    task_id: str
    task_status: str
    retained_result_count: int
    disposition: str
    requires_operator_decision: bool
    result_outcome: str | None = None


@dataclass(frozen=True)
class CampaignReconciliationReport:
    schema: str
    campaign_id: str
    tasks: tuple[TaskReconciliation, ...]
    consistent_task_ids: tuple[str, ...]
    operator_decision_task_ids: tuple[str, ...]
    duplicate_execution_risk_task_ids: tuple[str, ...]
    automatic_changes: bool = False
    execution_started: bool = False
    experiments_rerun: bool = False

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def reconcile_campaign_execution(campaign: ResearchCampaign) -> CampaignReconciliationReport:
    """Compare computational task states with retained results; do not mutate."""
    _checked(campaign)
    results_by_task: dict[str, list[dict[str, Any]]] = {}
    for result in campaign.results:
        results_by_task.setdefault(result["task_id"], []).append(result)

    rows: list[TaskReconciliation] = []
    consistent: list[str] = []
    decisions: list[str] = []
    duplicate_risks: list[str] = []
    candidate_task_ids = {candidate.spec.task_id for candidate in campaign.candidates}
    for task in campaign.plan.tasks:
        if task.task_id not in candidate_task_ids:
            continue
        retained = results_by_task.get(task.task_id, [])
        outcome = retained[0].get("outcome") if len(retained) == 1 else None
        if len(retained) > 1:
            disposition, needs_decision = "DUPLICATE_RETAINED_RESULTS", True
            duplicate_risks.append(task.task_id)
        elif task.status == "RUNNING" and not retained:
            disposition, needs_decision = "INTERRUPTED_WITHOUT_RETAINED_RESULT", True
        elif task.status == "RUNNING" and retained:
            disposition, needs_decision = "RESULT_RETAINED_STATUS_UNCOMMITTED", True
        elif task.status == "QUEUED" and retained:
            disposition, needs_decision = "RESULT_EXISTS_BUT_TASK_IS_QUEUED", True
            duplicate_risks.append(task.task_id)
        elif task.status in {"COMPLETED", "FAILED"} and not retained:
            disposition, needs_decision = "TERMINAL_TASK_MISSING_RESULT", True
        elif task.status == "COMPLETED" and outcome in TERMINAL_SUCCESS:
            disposition, needs_decision = "CONSISTENT_COMPLETED_RESULT", False
            consistent.append(task.task_id)
        elif task.status == "FAILED" and outcome in TERMINAL_FAILURE:
            disposition, needs_decision = "CONSISTENT_FAILED_RESULT", False
            consistent.append(task.task_id)
        elif task.status in {"COMPLETED", "FAILED"}:
            disposition, needs_decision = "TASK_RESULT_OUTCOME_MISMATCH", True
        else:
            disposition, needs_decision = "NO_EXECUTION_RECONCILIATION_REQUIRED", False
            consistent.append(task.task_id)
        rows.append(TaskReconciliation(
            task.task_id, task.status, len(retained), disposition, needs_decision,
            outcome,
        ))
        if needs_decision:
            decisions.append(task.task_id)

    return CampaignReconciliationReport(
        RECONCILIATION_SCHEMA, campaign.campaign_id, tuple(rows),
        tuple(consistent), tuple(decisions), tuple(duplicate_risks),
    )


def resolve_interrupted_task(
    campaign: ResearchCampaign,
    task_id: str,
    *,
    decision: str,
    decided_by: str,
    actual_cost: float | None = None,
    note: str = "",
) -> ResearchCampaign:
    """Apply an explicit operator disposition; never execute or replay work.

    Decisions:
    - CONFIRM_NOT_EXECUTED: only valid without a retained result; requeues task.
    - CONFIRM_RETAINED_RESULT: only valid with one retained result; commits its
      terminal state and caller-supplied actual cost.
    - MARK_BLOCKED: quarantines the task without asserting whether it ran.
    """
    _checked(campaign)
    if not isinstance(decided_by, str) or not decided_by.strip():
        raise ValueError("decided_by must identify the operator")
    if not isinstance(note, str):
        raise ValueError("note must be a string")
    matches = [task for task in campaign.plan.tasks if task.task_id == task_id]
    if len(matches) != 1:
        raise KeyError(f"unknown task: {task_id}")
    task = matches[0]
    candidate_task_ids = {candidate.spec.task_id for candidate in campaign.candidates}
    if task_id not in candidate_task_ids:
        raise ValueError("task is not a registered computational experiment")
    retained = [result for result in campaign.results if result.get("task_id") == task_id]
    if len(retained) > 1:
        raise ValueError("multiple retained results require manual evidence investigation")
    if task.status not in {"RUNNING", "QUEUED"}:
        raise ValueError("only RUNNING or QUEUED tasks can be reconciled")

    if decision == "CONFIRM_NOT_EXECUTED":
        if retained:
            raise ValueError("cannot confirm not executed when a retained result exists")
        if task.status != "RUNNING":
            raise ValueError("CONFIRM_NOT_EXECUTED applies only to interrupted RUNNING tasks")
        new_status = "QUEUED"
        revised_reserved = campaign.plan.reserved - task.estimated_cost
        revised_spent = campaign.plan.spent
    elif decision == "CONFIRM_RETAINED_RESULT":
        if task.status != "RUNNING":
            raise ValueError("CONFIRM_RETAINED_RESULT applies only to interrupted RUNNING tasks")
        if len(retained) != 1:
            raise ValueError("one retained result is required to confirm its completion")
        outcome = retained[0].get("outcome")
        if outcome in TERMINAL_SUCCESS:
            new_status = "COMPLETED"
        elif outcome in TERMINAL_FAILURE:
            new_status = "FAILED"
        else:
            raise ValueError("retained result has no recognized terminal outcome")
        if (isinstance(actual_cost, bool) or not isinstance(actual_cost, (int, float))
                or not math.isfinite(actual_cost) or actual_cost < 0):
            raise ValueError("actual_cost must be finite and non-negative")
        revised_reserved = campaign.plan.reserved - task.estimated_cost
        revised_spent = campaign.plan.spent + actual_cost
    elif decision == "MARK_BLOCKED":
        new_status = "BLOCKED"
        revised_reserved = campaign.plan.reserved - task.estimated_cost if task.status == "RUNNING" else campaign.plan.reserved
        revised_spent = campaign.plan.spent
    else:
        raise ValueError("unsupported operator decision")

    if revised_reserved < 0:
        raise ValueError("task reservation is inconsistent with plan accounting")
    if revised_spent + revised_reserved > campaign.plan.budget:
        raise ValueError("operator-reconciled cost exceeds the campaign budget")
    revised_tasks = tuple(
        replace(item, status=new_status) if item.task_id == task_id else item
        for item in campaign.plan.tasks
    )
    plan = replace(campaign.plan, tasks=revised_tasks,
                   reserved=revised_reserved, spent=revised_spent)
    revised = replace(campaign, plan=plan)
    revised = _event(revised, "INTERRUPTED_TASK_OPERATOR_RECONCILED", task_id, {
        "decision": decision,
        "decided_by": decided_by.strip(),
        "actual_cost": actual_cost,
        "note": note,
        "retained_result_count": len(retained),
        "execution_started_by_reconciliation": False,
        "experiments_rerun": False,
    })
    return _checked(revised)
