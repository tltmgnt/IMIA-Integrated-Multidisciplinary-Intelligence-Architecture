"""Milestone 216: six-problem research prioritization and resource allocation.

Ranks caller-defined research tasks using explicit, bounded decision inputs. It is
a planning aid, not a claim about theorem solvability or proof validity.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
import hashlib
import json
import math
from typing import Iterable

from imia.six_problem_evidence_dashboard_215 import MILLENNIUM_PROBLEMS

TASK_TYPES = frozenset({
    "EVIDENCE_GAP", "FORMALIZATION", "COMPUTATION", "COUNTEREXAMPLE_SEARCH",
    "INDEPENDENT_REPRODUCTION", "ADJUDICATION", "EXTERNAL_REVIEW",
})
METRIC_FIELDS = (
    "impact", "urgency", "information_gain", "risk_reduction", "feasibility"
)


def _text(value: str, field: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} must be a non-empty string")


def _unit(value: float, field: str) -> None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{field} must be numeric")
    if not math.isfinite(value) or not 0.0 <= value <= 1.0:
        raise ValueError(f"{field} must be between 0 and 1")


def _digest(value: object) -> str:
    raw = json.dumps(value, sort_keys=True, separators=(",", ":"),
                     ensure_ascii=False, allow_nan=False).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


@dataclass(frozen=True)
class ResearchTask:
    task_id: str
    problem_id: str
    task_type: str
    description: str
    dependencies: tuple[str, ...]
    impact: float
    urgency: float
    information_gain: float
    risk_reduction: float
    feasibility: float
    required_resources: tuple[tuple[str, float], ...]

    def validate(self) -> "ResearchTask":
        _text(self.task_id, "task_id")
        _text(self.description, "description")
        if self.problem_id not in MILLENNIUM_PROBLEMS:
            raise ValueError("unsupported Millennium problem_id")
        if self.task_type not in TASK_TYPES:
            raise ValueError("unsupported task_type")
        if not isinstance(self.dependencies, tuple) or any(
                not isinstance(x, str) or not x.strip() for x in self.dependencies):
            raise ValueError("dependencies must be a tuple of non-empty task IDs")
        if self.task_id in self.dependencies or len(set(self.dependencies)) != len(self.dependencies):
            raise ValueError("task dependencies must be unique and cannot include itself")
        for field in METRIC_FIELDS:
            _unit(getattr(self, field), field)
        if not isinstance(self.required_resources, tuple) or not self.required_resources:
            raise ValueError("required_resources must be a non-empty tuple")
        names = []
        for item in self.required_resources:
            if not isinstance(item, tuple) or len(item) != 2:
                raise ValueError("resource requirements must be (resource_name, amount) pairs")
            name, amount = item
            _text(name, "resource name")
            if isinstance(amount, bool) or not isinstance(amount, (int, float)) or not math.isfinite(amount) or amount <= 0:
                raise ValueError("resource amounts must be positive numbers")
            names.append(name)
        if len(names) != len(set(names)):
            raise ValueError("duplicate resource name")
        return self


@dataclass(frozen=True)
class TaskRanking:
    task_id: str
    problem_id: str
    task_type: str
    base_score: float
    dependency_leverage: float
    priority_score: float
    downstream_task_count: int


@dataclass(frozen=True)
class AllocationDecision:
    task_id: str
    selected: bool
    reason: str
    priority_score: float
    resource_requirements: tuple[tuple[str, float], ...]


@dataclass(frozen=True)
class ResearchAllocationPlan:
    rankings: tuple[TaskRanking, ...]
    decisions: tuple[AllocationDecision, ...]
    initial_capacity: tuple[tuple[str, float], ...]
    remaining_capacity: tuple[tuple[str, float], ...]
    completed_task_ids: tuple[str, ...]
    selected_task_ids: tuple[str, ...]
    deferred_task_ids: tuple[str, ...]
    proof_validity: str
    theorem_resolution: str
    claim_state_mutated: bool
    plan_sha256: str


def _check_acyclic(tasks: dict[str, ResearchTask]) -> None:
    visiting, visited = set(), set()

    def visit(task_id: str) -> None:
        if task_id in visiting:
            raise ValueError("task dependency graph contains a cycle")
        if task_id in visited:
            return
        visiting.add(task_id)
        for dependency in tasks[task_id].dependencies:
            if dependency not in tasks:
                raise ValueError(f"unknown dependency: {dependency}")
            visit(dependency)
        visiting.remove(task_id)
        visited.add(task_id)

    for task_id in tasks:
        visit(task_id)


def build_research_allocation_plan(
    tasks: Iterable[ResearchTask],
    *,
    resource_capacity: tuple[tuple[str, float], ...],
    completed_task_ids: tuple[str, ...] = (),
) -> ResearchAllocationPlan:
    """Rank tasks and greedily allocate available resources with dependency gating."""
    task_map = {}
    for task in tasks:
        task.validate()
        if task.task_id in task_map:
            raise ValueError("duplicate task_id")
        task_map[task.task_id] = task
    _check_acyclic(task_map)

    if not isinstance(completed_task_ids, tuple) or any(
            not isinstance(x, str) or not x.strip() for x in completed_task_ids):
        raise ValueError("completed_task_ids must be a tuple of task IDs")
    if len(set(completed_task_ids)) != len(completed_task_ids):
        raise ValueError("completed_task_ids must be unique")
    if set(completed_task_ids) - set(task_map):
        raise ValueError("completed_task_ids must refer to supplied tasks")

    if not isinstance(resource_capacity, tuple) or not resource_capacity:
        raise ValueError("resource_capacity must be a non-empty tuple")
    capacity = {}
    for item in resource_capacity:
        if not isinstance(item, tuple) or len(item) != 2:
            raise ValueError("resource capacity must be (resource_name, amount) pairs")
        name, amount = item
        _text(name, "resource capacity name")
        if isinstance(amount, bool) or not isinstance(amount, (int, float)) or not math.isfinite(amount) or amount < 0:
            raise ValueError("resource capacities must be non-negative numbers")
        if name in capacity:
            raise ValueError("duplicate resource capacity")
        capacity[name] = float(amount)
    for task in task_map.values():
        unknown = {name for name, _ in task.required_resources} - set(capacity)
        if unknown:
            raise ValueError(f"resource capacity missing for: {sorted(unknown)}")

    downstream = {task_id: 0 for task_id in task_map}
    for task in task_map.values():
        for dependency in task.dependencies:
            downstream[dependency] += 1

    # Transparent weights sum to 1.0; scores are prioritization signals, not probabilities.
    weights = {
        "impact": 0.25, "urgency": 0.20, "information_gain": 0.20,
        "risk_reduction": 0.20, "feasibility": 0.15,
    }
    rankings = []
    for task_id, task in task_map.items():
        base = sum(weights[field] * getattr(task, field) for field in METRIC_FIELDS)
        leverage = 1.0 + min(0.5, 0.1 * downstream[task_id])
        rankings.append(TaskRanking(
            task_id, task.problem_id, task.task_type, round(base * 100, 6),
            round(leverage, 6), round(base * leverage * 100, 6), downstream[task_id],
        ))
    rank_by_id = {item.task_id: item for item in rankings}
    remaining = dict(capacity)
    selected = set(completed_task_ids)
    selected_new = []
    decisions = {}
    pending = set(task_map) - selected

    while pending:
        ready = [task_id for task_id in pending
                 if set(task_map[task_id].dependencies).issubset(selected)]
        if not ready:
            break
        ready.sort(key=lambda task_id: (-rank_by_id[task_id].priority_score, task_id))
        made_progress = False
        for task_id in ready:
            task = task_map[task_id]
            requirements = dict(task.required_resources)
            if all(requirements[name] <= remaining[name] for name in requirements):
                for name, amount in requirements.items():
                    remaining[name] -= amount
                selected.add(task_id)
                selected_new.append(task_id)
                decisions[task_id] = AllocationDecision(
                    task_id, True, "ALLOCATED_WITH_DEPENDENCIES_SATISFIED",
                    rank_by_id[task_id].priority_score, task.required_resources,
                )
                pending.remove(task_id)
                made_progress = True
                break
            decisions[task_id] = AllocationDecision(
                task_id, False, "INSUFFICIENT_RESOURCE_CAPACITY",
                rank_by_id[task_id].priority_score, task.required_resources,
            )
            pending.remove(task_id)
        if not made_progress and not ready:
            break

    for task_id in sorted(pending):
        unmet = tuple(dep for dep in task_map[task_id].dependencies if dep not in selected)
        reason = "BLOCKED_BY_DEPENDENCY:" + ",".join(unmet) if unmet else "NOT_ALLOCATED"
        decisions[task_id] = AllocationDecision(
            task_id, False, reason, rank_by_id[task_id].priority_score,
            task_map[task_id].required_resources,
        )

    ordered_rankings = tuple(sorted(
        rankings, key=lambda item: (-item.priority_score, item.task_id)))
    ordered_decisions = tuple(decisions[task_id] for task_id in sorted(decisions))
    fields = dict(
        rankings=ordered_rankings,
        decisions=ordered_decisions,
        initial_capacity=tuple(sorted(capacity.items())),
        remaining_capacity=tuple(sorted(remaining.items())),
        completed_task_ids=tuple(sorted(completed_task_ids)),
        selected_task_ids=tuple(selected_new),
        deferred_task_ids=tuple(sorted(task_id for task_id, d in decisions.items() if not d.selected)),
        proof_validity="NOT_VERIFIED",
        theorem_resolution="NOT_ASSESSED",
        claim_state_mutated=False,
    )
    return ResearchAllocationPlan(**fields, plan_sha256=_digest(fields))


def validate_research_allocation_plan(plan: ResearchAllocationPlan) -> bool:
    if not isinstance(plan, ResearchAllocationPlan):
        raise ValueError("ResearchAllocationPlan required")
    fields = {key: value for key, value in asdict(plan).items() if key != "plan_sha256"}
    if _digest(fields) != plan.plan_sha256:
        raise ValueError("allocation plan digest mismatch")
    if (plan.proof_validity, plan.theorem_resolution, plan.claim_state_mutated) != (
            "NOT_VERIFIED", "NOT_ASSESSED", False):
        raise ValueError("allocation plan cannot promote proof or theorem state")
    return True
