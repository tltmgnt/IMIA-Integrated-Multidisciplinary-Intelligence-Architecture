"""Connect adaptive research tasks to IMIA's bounded computational experiment.

Only the existing deterministic bounded-integer workflow is executable here.
Experiment outputs remain scoped computational results, not scientific truth.
"""
from __future__ import annotations

from dataclasses import dataclass
import json
import math
from typing import Any

from imia.adaptive_research import (
    ResearchPlan,
    ResearchTask,
    add_research_task,
    record_task_outcome,
)
from imia.experiment import create_experiment_record, replay_experiment


@dataclass(frozen=True)
class ComputationalExperimentSpec:
    task_id: str
    question: str
    problem: dict[str, Any]
    max_states: int = 100_000
    software_version: str = "0.1.0"
    environment: dict[str, Any] | None = None
    estimated_cost: float = 1.0

    def validate(self) -> list[str]:
        errors: list[str] = []
        if not isinstance(self.task_id, str) or not self.task_id.strip():
            errors.append("task_id must be non-empty")
        if not isinstance(self.question, str) or not self.question.strip():
            errors.append("question must be non-empty")
        if not isinstance(self.problem, dict):
            errors.append("problem must be a JSON object")
        if type(self.max_states) is not int or self.max_states < 1:
            errors.append("max_states must be a positive integer")
        if not isinstance(self.software_version, str) or not self.software_version.strip():
            errors.append("software_version must be non-empty")
        if (isinstance(self.estimated_cost, bool)
                or not isinstance(self.estimated_cost, (int, float))
                or not math.isfinite(self.estimated_cost)
                or self.estimated_cost < 0):
            errors.append("estimated_cost must be non-negative")
        try:
            json.dumps(self.environment or {}, sort_keys=True, allow_nan=False)
        except (TypeError, ValueError):
            errors.append("environment must contain finite JSON-compatible values")
        return errors

    def to_task(self, *, priority: int = 0, parent_task_id: str | None = None) -> ResearchTask:
        errors = self.validate()
        if errors:
            raise ValueError("; ".join(errors))
        return ResearchTask(
            task_id=self.task_id,
            question=self.question,
            task_type="COMPUTATIONAL_EXPERIMENT",
            priority=priority,
            estimated_cost=self.estimated_cost,
            parent_task_id=parent_task_id,
            evidence_state="HYPOTHESIZED",
        )


def enqueue_computational_experiment(
    plan: ResearchPlan,
    spec: ComputationalExperimentSpec,
    *,
    priority: int = 0,
    parent_task_id: str | None = None,
) -> ResearchPlan:
    """Queue a declared bounded experiment; this does not execute it."""
    return add_research_task(
        plan, spec.to_task(priority=priority, parent_task_id=parent_task_id)
    )


def execute_computational_experiment(
    plan: ResearchPlan,
    spec: ComputationalExperimentSpec,
    *,
    actual_cost: float | None = None,
    follow_up_tasks: tuple[ResearchTask, ...] = (),
) -> dict[str, Any]:
    """Execute and replay a queued experiment, then reconcile its research task.

    The task must already be RUNNING in the supplied plan. A replayed
    NO_FEASIBLE_CANDIDATE is a completed negative result for the encoded finite
    search space, not a scientific disproof. Execution errors remain FAILED
    task outcomes and are retained in the returned result.
    """
    errors = spec.validate() + plan.validate()
    if errors:
        raise ValueError("; ".join(errors))
    matches = [task for task in plan.tasks if task.task_id == spec.task_id]
    if len(matches) != 1:
        raise KeyError(f"unknown experiment task: {spec.task_id}")
    task = matches[0]
    if task.status != "RUNNING":
        raise ValueError("experiment task must be RUNNING before execution")
    if task.task_type != "COMPUTATIONAL_EXPERIMENT":
        raise ValueError("task type must be COMPUTATIONAL_EXPERIMENT")
    cost = task.estimated_cost if actual_cost is None else actual_cost

    try:
        record = create_experiment_record(
            spec.problem,
            max_states=spec.max_states,
            software_version=spec.software_version,
            environment=spec.environment,
        )
    except ValueError as exc:
        revised = record_task_outcome(
            plan, spec.task_id, outcome="FAILED", actual_cost=cost,
            outcome_note=f"EXECUTION_FAILED: {exc}",
            follow_up_tasks=follow_up_tasks,
        )
        return {
            "schema": "imia.adaptive-experiment-result.v1",
            "task_id": spec.task_id,
            "outcome": "EXECUTION_FAILED",
            "task_plan": revised.to_dict(),
            "experiment_record": None,
            "replay": None,
            "errors": [str(exc)],
            "knowledge_promoted": False,
            "scientific_truth_established": False,
        }

    replay = replay_experiment(record)
    artifact = record["run_artifact"]
    if replay["valid"] and replay["reproduced"]:
        outcome = (
            "REPRODUCED_FEASIBLE_CANDIDATE"
            if artifact["candidate"]["status"] == "CANDIDATE"
            else "REPRODUCED_NO_FEASIBLE_CANDIDATE"
        )
        task_status = "COMPLETED"
    elif replay["valid"]:
        outcome = "REPLAY_DIVERGED"
        task_status = "FAILED"
    else:
        outcome = "REPLAY_INVALID"
        task_status = "FAILED"

    revised = record_task_outcome(
        plan,
        spec.task_id,
        outcome=task_status,
        actual_cost=cost,
        outcome_note=outcome,
        follow_up_tasks=follow_up_tasks,
    )
    return {
        "schema": "imia.adaptive-experiment-result.v1",
        "task_id": spec.task_id,
        "outcome": outcome,
        "task_plan": revised.to_dict(),
        "experiment_record": record,
        "replay": replay,
        "candidate_status": artifact["candidate"]["status"],
        "verification_status": artifact["verification"]["status"],
        "disposition": artifact["disposition"],
        "result_digest": record["result_digest"],
        "knowledge_promoted": False,
        "scientific_truth_established": False,
    }
