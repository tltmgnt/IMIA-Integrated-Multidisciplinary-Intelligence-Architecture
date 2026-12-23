"""Bridge adaptive research orchestration to existing IMIA research engines.

Generated hypotheses and agent proposals become investigation tasks only.
They are not findings, verified claims, or proof of scientific correctness.
"""
from __future__ import annotations

from dataclasses import asdict
from typing import Any

from imia.adaptive_research import ResearchPlan, ResearchTask, add_research_task
from imia.agent_runtime import Provider, run_research
from imia.hypothesis import generate_hypotheses


def enqueue_gap_hypotheses(
    plan: ResearchPlan,
    gap_report: dict[str, Any],
    *,
    limit: int = 10,
    priority: int = 0,
    estimated_cost: float = 1.0,
) -> tuple[ResearchPlan, tuple[dict[str, Any], ...]]:
    """Convert existing TGA hypothesis proposals into queued research tasks."""
    if isinstance(limit, bool) or not isinstance(limit, int) or limit < 0:
        raise ValueError("limit must be a non-negative integer")
    if isinstance(priority, bool) or not isinstance(priority, int):
        raise ValueError("priority must be an integer")
    if (isinstance(estimated_cost, bool)
            or not isinstance(estimated_cost, (int, float))
            or estimated_cost < 0):
        raise ValueError("estimated_cost must be non-negative")

    hypotheses = generate_hypotheses(gap_report, limit=limit)
    revised = plan
    for hypothesis in hypotheses:
        task = ResearchTask(
            task_id=hypothesis["id"],
            question=hypothesis["statement"],
            task_type="HYPOTHESIS_INVESTIGATION",
            priority=priority,
            estimated_cost=estimated_cost,
            evidence_state="HYPOTHESIZED",
        )
        revised = add_research_task(revised, task)
    return revised, tuple(hypotheses)


def execute_agent_research_task(
    provider: Provider,
    task: ResearchTask,
    evidence_ids: tuple[str, ...] = (),
) -> dict[str, Any]:
    """Run the existing multi-role agent runtime for a task; preserve proposal status."""
    errors = task.validate()
    if errors:
        raise ValueError("; ".join(errors))
    if task.status != "RUNNING":
        raise ValueError("research task must be RUNNING before execution")
    result = run_research(provider, task.question, evidence_ids)
    return {
        "schema": "imia.agent-research-task-result.v1",
        "task_id": task.task_id,
        "task_type": task.task_type,
        "completed": result.completed,
        "proposals": [asdict(proposal) for proposal in result.proposals],
        "error": result.error,
        "evidence_ids_supplied": list(evidence_ids),
        "epistemic_status": "PROPOSED" if result.proposals else "UNVERIFIED",
        "knowledge_promoted": False,
        "scientific_truth_established": False,
    }


def proposal_follow_up_tasks(
    task_id: str,
    result: dict[str, Any],
    *,
    priority: int = 0,
    estimated_cost: float = 1.0,
) -> tuple[ResearchTask, ...]:
    """Turn agent proposals into explicit review/investigation tasks, never findings."""
    if not isinstance(result, dict) or result.get("task_id") != task_id:
        raise ValueError("result must belong to the supplied task_id")
    proposals = result.get("proposals")
    if not isinstance(proposals, list):
        raise ValueError("result proposals must be a list")
    tasks: list[ResearchTask] = []
    seen_roles: set[str] = set()
    for proposal in proposals:
        if not isinstance(proposal, dict):
            raise ValueError("each proposal must be an object")
        role = proposal.get("role")
        statement = proposal.get("statement")
        if not isinstance(role, str) or not role.strip() or role in seen_roles:
            raise ValueError("proposal roles must be non-empty and unique")
        if not isinstance(statement, str) or not statement.strip():
            raise ValueError("proposal statement must be non-empty")
        seen_roles.add(role)
        tasks.append(ResearchTask(
            task_id=f"{task_id}-review-{role}",
            question=f"Critically investigate this {role} proposal: {statement}",
            task_type=f"AGENT_PROPOSAL_REVIEW_{role.upper()}",
            priority=priority,
            estimated_cost=estimated_cost,
            parent_task_id=task_id,
            evidence_state="UNVERIFIED",
        ))
    return tuple(tasks)
