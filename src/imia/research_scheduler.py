"""Adaptive, dependency-aware research task scheduling and resource reservations.

The scheduler produces dispatch decisions; it does not execute tools. A worker or
orchestrator must explicitly start, complete, fail, or confirm cancellation.
"""
from __future__ import annotations

import hashlib
import json
import math
from collections.abc import Iterable, Mapping
from copy import deepcopy
from dataclasses import dataclass, replace
from functools import wraps
from threading import RLock
from types import MappingProxyType
from typing import Any

SCHEMA = "imia.adaptive-research-scheduler.v1"


def _synchronized(method):
    """Serialize scheduler state access; RLock permits nested public operations."""
    @wraps(method)
    def wrapped(self, *args, **kwargs):
        with self._lock:
            return method(self, *args, **kwargs)
    return wrapped


def _canonical(value: Any) -> bytes:
    return json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
        allow_nan=False,
    ).encode("utf-8")


def _digest(value: Any) -> str:
    return hashlib.sha256(_canonical(value)).hexdigest()


@dataclass(frozen=True)
class ResearchTaskSpec:
    task_id: str
    question_id: str
    priority: float
    estimated_cost: float
    cpu_units: int = 1
    memory_mb: int = 256
    dependencies: tuple[str, ...] = ()
    max_attempts: int = 1

    def validate(self) -> list[str]:
        errors = []
        for name in ("task_id", "question_id"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                errors.append(f"{name} must be a non-empty string")
        if (isinstance(self.priority, bool) or not isinstance(self.priority, (int, float))
                or not math.isfinite(self.priority) or not 0 <= self.priority <= 1):
            errors.append("priority must be finite and between 0 and 1")
        if (isinstance(self.estimated_cost, bool)
                or not isinstance(self.estimated_cost, (int, float))
                or not math.isfinite(self.estimated_cost) or self.estimated_cost < 0):
            errors.append("estimated_cost must be finite and non-negative")
        for name in ("cpu_units", "memory_mb", "max_attempts"):
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, int) or value < 1:
                errors.append(f"{name} must be a positive integer")
        if not isinstance(self.dependencies, tuple) or any(
            not isinstance(dep, str) or not dep.strip() for dep in self.dependencies
        ):
            errors.append("dependencies must be a tuple of non-empty task IDs")
        elif len(self.dependencies) != len(set(self.dependencies)):
            errors.append("dependencies must be unique")
        return errors


@dataclass
class _Task:
    spec: ResearchTaskSpec
    sequence: int
    queued_epoch: int
    status: str = "QUEUED"
    attempts: int = 0
    actual_cost: float = 0.0
    last_error: str | None = None
    cancellation_reason: str | None = None
    recovery_required: bool = False


class AdaptiveResearchScheduler:
    """Priority/dependency scheduler with reservations, retry and cancellation."""

    def __init__(
        self,
        *,
        max_parallel_tasks: int = 2,
        cpu_units: int = 2,
        memory_mb: int = 2048,
        aging_per_round: float = 0.05,
    ) -> None:
        for name, value in (
            ("max_parallel_tasks", max_parallel_tasks),
            ("cpu_units", cpu_units),
            ("memory_mb", memory_mb),
        ):
            if isinstance(value, bool) or not isinstance(value, int) or value < 1:
                raise ValueError(f"{name} must be a positive integer")
        if (isinstance(aging_per_round, bool)
                or not isinstance(aging_per_round, (int, float))
                or not math.isfinite(aging_per_round) or aging_per_round < 0):
            raise ValueError("aging_per_round must be finite and non-negative")
        self._lock = RLock()
        self.max_parallel_tasks = max_parallel_tasks
        self.cpu_capacity = cpu_units
        self.memory_capacity_mb = memory_mb
        self.aging_per_round = float(aging_per_round)
        self.epoch = 0
        self._tasks: dict[str, _Task] = {}
        self._reservations: dict[str, dict[str, float | int]] = {}
        self._events: list[dict[str, Any]] = []

    @property
    @_synchronized
    def tasks(self) -> Mapping[str, _Task]:
        """Return detached task records behind a read-only mapping."""
        return MappingProxyType({
            task_id: replace(task) for task_id, task in self._tasks.items()
        })

    @property
    @_synchronized
    def reservations(self) -> Mapping[str, Mapping[str, float | int]]:
        """Return detached, read-only reservation records."""
        return MappingProxyType({
            task_id: MappingProxyType(dict(reservation))
            for task_id, reservation in self._reservations.items()
        })

    @property
    @_synchronized
    def events(self) -> tuple[dict[str, Any], ...]:
        """Return a detached event history; callers cannot mutate the audit chain."""
        return tuple(deepcopy(self._events))

    @property
    @_synchronized
    def reserved_cost(self) -> float:
        return sum(float(item["estimated_cost"]) for item in self._reservations.values())

    @property
    @_synchronized
    def reserved_cpu(self) -> int:
        return sum(int(item["cpu_units"]) for item in self._reservations.values())

    @property
    @_synchronized
    def reserved_memory_mb(self) -> int:
        return sum(int(item["memory_mb"]) for item in self._reservations.values())

    @property
    @_synchronized
    def active_slots(self) -> int:
        return len(self._reservations)

    @_synchronized
    def submit_many(self, specs: Iterable[ResearchTaskSpec]) -> list[str]:
        values = list(specs)
        if any(not isinstance(spec, ResearchTaskSpec) for spec in values):
            raise TypeError("specs must contain ResearchTaskSpec values")
        for spec in values:
            errors = spec.validate()
            if errors:
                raise ValueError(f"invalid task {spec.task_id!r}: {'; '.join(errors)}")
        ids = [spec.task_id for spec in values]
        if len(ids) != len(set(ids)) or any(task_id in self._tasks for task_id in ids):
            raise ValueError("task_id values must be unique across the scheduler")
        proposed = {spec.task_id: spec for spec in values}
        for spec in values:
            if spec.task_id in spec.dependencies:
                raise ValueError("a task cannot depend on itself")
            for dep in spec.dependencies:
                if dep not in self._tasks and dep not in proposed:
                    raise ValueError(f"unknown dependency {dep!r}")
        graph = {task_id: tuple(task.spec.dependencies)
                 for task_id, task in self._tasks.items()}
        graph.update({task_id: spec.dependencies for task_id, spec in proposed.items()})
        visiting: set[str] = set()
        visited: set[str] = set()

        def visit(task_id: str) -> None:
            if task_id in visiting:
                raise ValueError("task dependencies must be acyclic")
            if task_id in visited:
                return
            visiting.add(task_id)
            for dep in graph.get(task_id, ()):
                visit(dep)
            visiting.remove(task_id)
            visited.add(task_id)

        for task_id in graph:
            visit(task_id)

        created = []
        for spec in values:
            task = _Task(spec=spec, sequence=len(self._tasks), queued_epoch=self.epoch)
            self._tasks[spec.task_id] = task
            created.append(spec.task_id)
            self._record("TASK_SUBMITTED", {
                "task_id": spec.task_id, "question_id": spec.question_id,
                "priority": float(spec.priority), "estimated_cost": float(spec.estimated_cost),
                "dependencies": list(spec.dependencies),
            })
        return created

    @_synchronized
    def schedule(self, *, available_budget: float) -> dict[str, Any]:
        if (isinstance(available_budget, bool)
                or not isinstance(available_budget, (int, float))
                or not math.isfinite(available_budget) or available_budget < 0):
            raise ValueError("available_budget must be finite and non-negative")
        self.epoch += 1
        available_cost = max(0.0, float(available_budget) - self.reserved_cost)
        available_cpu = self.cpu_capacity - self.reserved_cpu
        available_memory = self.memory_capacity_mb - self.reserved_memory_mb
        available_slots = self.max_parallel_tasks - self.active_slots

        for task in self._tasks.values():
            if task.status != "QUEUED":
                continue
            dependency_states = [self._tasks[dep].status for dep in task.spec.dependencies]
            if any(state in {"FAILED", "CANCELLED", "BLOCKED"} for state in dependency_states):
                task.status = "BLOCKED"
                self._record("TASK_BLOCKED_DEPENDENCY", {
                    "task_id": task.spec.task_id, "dependency_states": dependency_states,
                })

        ready = [
            task for task in self._tasks.values()
            if task.status == "QUEUED"
            and all(self._tasks[dep].status == "COMPLETED" for dep in task.spec.dependencies)
        ]
        ready.sort(key=lambda task: (
            -(min(1.0, float(task.spec.priority)
                  + (self.epoch - task.queued_epoch) * self.aging_per_round)),
            task.spec.estimated_cost,
            task.sequence,
            task.spec.task_id,
        ))
        assigned = []
        deferred = []
        for task in ready:
            spec = task.spec
            if spec.estimated_cost > float(available_budget) + 1e-12:
                task.status = "BLOCKED"
                self._record("TASK_BLOCKED_BUDGET", {
                    "task_id": spec.task_id, "estimated_cost": float(spec.estimated_cost),
                    "available_budget": float(available_budget),
                })
                continue
            if spec.cpu_units > self.cpu_capacity or spec.memory_mb > self.memory_capacity_mb:
                task.status = "BLOCKED"
                self._record("TASK_BLOCKED_RESOURCE_CAPACITY", {
                    "task_id": spec.task_id, "cpu_units": spec.cpu_units,
                    "memory_mb": spec.memory_mb,
                })
                continue
            if available_slots <= 0:
                deferred.append({"task_id": spec.task_id, "reason": "PARALLEL_SLOT_LIMIT"})
                continue
            if spec.estimated_cost > available_cost + 1e-12:
                deferred.append({"task_id": spec.task_id, "reason": "BUDGET_RESERVED"})
                continue
            if spec.cpu_units > available_cpu or spec.memory_mb > available_memory:
                deferred.append({"task_id": spec.task_id, "reason": "RESOURCE_CAPACITY"})
                continue
            reservation = {
                "estimated_cost": float(spec.estimated_cost),
                "cpu_units": spec.cpu_units,
                "memory_mb": spec.memory_mb,
            }
            self._reservations[spec.task_id] = reservation
            task.status = "SCHEDULED"
            available_cost -= float(spec.estimated_cost)
            available_cpu -= spec.cpu_units
            available_memory -= spec.memory_mb
            available_slots -= 1
            assigned.append({
                "task_id": spec.task_id, "question_id": spec.question_id,
                "priority": float(spec.priority),
                "effective_priority": min(
                    1.0, float(spec.priority)
                    + (self.epoch - task.queued_epoch) * self.aging_per_round,
                ),
                "reservation": dict(reservation),
            })
            self._record("TASK_SCHEDULED", assigned[-1])
        result = {
            "schema": SCHEMA,
            "assigned": assigned,
            "deferred": deferred,
            "available_budget": float(available_budget),
            "reserved_cost": self.reserved_cost,
            "reserved_cpu": self.reserved_cpu,
            "reserved_memory_mb": self.reserved_memory_mb,
            "active_slots": self.active_slots,
            "max_parallel_tasks": self.max_parallel_tasks,
            "selection_is_execution": False,
        }
        self._record("SCHEDULE_COMPUTED", {
            "assigned_task_ids": [item["task_id"] for item in assigned],
            "deferred": deferred, "available_budget": float(available_budget),
        })
        return result

    @_synchronized
    def start(self, task_id: str) -> dict[str, Any]:
        task = self._get(task_id)
        if task.recovery_required:
            raise ValueError("task requires explicit recovery after session restore")
        if task.status != "SCHEDULED":
            raise ValueError("only a reserved SCHEDULED task can start")
        task.status = "RUNNING"
        task.attempts += 1
        self._record("TASK_STARTED", {"task_id": task_id, "attempt": task.attempts})
        return self.task_snapshot(task_id)

    @_synchronized
    def complete(self, task_id: str, *, actual_cost: float) -> dict[str, Any]:
        task = self._get(task_id)
        if task.recovery_required:
            raise ValueError("task requires explicit recovery after session restore")
        if task.status != "RUNNING":
            raise ValueError("only a RUNNING task can complete")
        cost = self._validate_actual_cost(actual_cost)
        reservation = self._release(task_id)
        task.actual_cost += cost
        task.status = "COMPLETED"
        overrun = cost > float(reservation["estimated_cost"]) + 1e-12
        self._record("TASK_COMPLETED", {
            "task_id": task_id, "actual_cost": cost,
            "reserved_cost": float(reservation["estimated_cost"]),
            "estimate_exceeded": overrun,
        })
        return self.task_snapshot(task_id)

    @_synchronized
    def fail(
        self, task_id: str, *, actual_cost: float, error: str,
        retryable: bool = True,
    ) -> dict[str, Any]:
        task = self._get(task_id)
        if task.recovery_required:
            raise ValueError("task requires explicit recovery after session restore")
        if task.status != "RUNNING":
            raise ValueError("only a RUNNING task can fail")
        if not isinstance(error, str) or not error.strip():
            raise ValueError("error must be a non-empty string")
        if type(retryable) is not bool:
            raise ValueError("retryable must be a boolean")
        cost = self._validate_actual_cost(actual_cost)
        reservation = self._release(task_id)
        task.actual_cost += cost
        task.last_error = error
        will_retry = retryable and task.attempts < task.spec.max_attempts
        task.status = "QUEUED" if will_retry else "FAILED"
        if will_retry:
            task.queued_epoch = self.epoch
        self._record("TASK_FAILED", {
            "task_id": task_id, "actual_cost": cost,
            "reserved_cost": float(reservation["estimated_cost"]),
            "retryable": retryable, "will_retry": will_retry,
            "error_digest": _digest(error),
        })
        return self.task_snapshot(task_id)

    @_synchronized
    def cancel(self, task_id: str, *, reason: str) -> dict[str, Any]:
        task = self._get(task_id)
        if not isinstance(reason, str) or not reason.strip():
            raise ValueError("reason must be a non-empty string")
        if task.status == "QUEUED":
            task.status = "CANCELLED"
        elif task.status == "SCHEDULED":
            self._release(task_id)
            task.status = "CANCELLED"
        elif task.status == "RUNNING":
            task.status = "CANCELLATION_REQUESTED"
        else:
            raise ValueError("task is not cancellable in its current state")
        task.cancellation_reason = reason
        self._record("TASK_CANCELLATION_REQUESTED", {
            "task_id": task_id, "reason_digest": _digest(reason),
            "status": task.status,
        })
        return self.task_snapshot(task_id)

    @_synchronized
    def confirm_cancelled(self, task_id: str, *, actual_cost: float) -> dict[str, Any]:
        task = self._get(task_id)
        if task.status != "CANCELLATION_REQUESTED":
            raise ValueError("task requires a pending cancellation request")
        cost = self._validate_actual_cost(actual_cost)
        self._release(task_id)
        task.actual_cost += cost
        task.status = "CANCELLED"
        self._record("TASK_CANCELLED", {"task_id": task_id, "actual_cost": cost})
        return self.task_snapshot(task_id)

    @_synchronized
    def recover_interrupted(
        self, task_id: str, *, actual_cost: float, reason: str,
        retryable: bool = True,
    ) -> dict[str, Any]:
        task = self._get(task_id)
        if task.status not in {"SCHEDULED", "RUNNING", "CANCELLATION_REQUESTED"}:
            raise ValueError("only active tasks can be recovered after interruption")
        if not isinstance(reason, str) or not reason.strip():
            raise ValueError("reason must be a non-empty string")
        if type(retryable) is not bool:
            raise ValueError("retryable must be a boolean")
        cost = self._validate_actual_cost(actual_cost)
        if task_id in self._reservations:
            self._release(task_id)
        elif task.status in {"RUNNING", "CANCELLATION_REQUESTED"}:
            raise ValueError("active task has no resource reservation")
        task.actual_cost += cost
        task.last_error = reason
        task.recovery_required = False
        will_retry = retryable and task.attempts < task.spec.max_attempts
        task.status = "QUEUED" if will_retry else "FAILED"
        if will_retry:
            task.queued_epoch = self.epoch
        self._record("TASK_RECOVERED_AFTER_INTERRUPTION", {
            "task_id": task_id, "actual_cost": cost,
            "retryable": retryable, "will_retry": will_retry,
            "reason_digest": _digest(reason),
        })
        return self.task_snapshot(task_id)

    @_synchronized
    def task_snapshot(self, task_id: str) -> dict[str, Any]:
        task = self._get(task_id)
        return {
            "task_id": task.spec.task_id,
            "question_id": task.spec.question_id,
            "sequence": task.sequence,
            "queued_epoch": task.queued_epoch,
            "recovery_required": task.recovery_required,
            "status": task.status,
            "attempts": task.attempts,
            "max_attempts": task.spec.max_attempts,
            "priority": float(task.spec.priority),
            "estimated_cost": float(task.spec.estimated_cost),
            "cpu_units": task.spec.cpu_units,
            "memory_mb": task.spec.memory_mb,
            "actual_cost": task.actual_cost,
            "last_error": task.last_error,
            "cancellation_reason": task.cancellation_reason,
            "reservation": dict(self._reservations.get(task_id, {})),
            "dependencies": list(task.spec.dependencies),
        }

    @_synchronized
    def snapshot(self) -> dict[str, Any]:
        return {
            "schema": SCHEMA,
            "epoch": self.epoch,
            "capacity": {
                "max_parallel_tasks": self.max_parallel_tasks,
                "cpu_units": self.cpu_capacity,
                "memory_mb": self.memory_capacity_mb,
            },
            "reserved": {
                "slots": self.active_slots, "cost": self.reserved_cost,
                "cpu_units": self.reserved_cpu, "memory_mb": self.reserved_memory_mb,
            },
            "tasks": [self.task_snapshot(task_id) for task_id in self._tasks],
            "events": [dict(event) for event in self._events],
            "event_count": len(self._events),
            "audit_valid": self.audit_is_valid(),
        }

    @classmethod
    def from_snapshot(
        cls, snapshot: Any, *, mark_interrupted: bool = True,
    ) -> AdaptiveResearchScheduler:
        """Restore validated scheduler state without dispatching interrupted work."""
        if not isinstance(snapshot, dict):
            raise TypeError("scheduler snapshot must be an object")
        if snapshot.get("schema") != SCHEMA:
            raise ValueError("scheduler snapshot schema is invalid")
        if type(mark_interrupted) is not bool:
            raise TypeError("mark_interrupted must be a boolean")
        capacity = snapshot.get("capacity")
        if not isinstance(capacity, dict):
            raise TypeError("scheduler snapshot capacity must be an object")
        scheduler = cls(
            max_parallel_tasks=capacity.get("max_parallel_tasks"),
            cpu_units=capacity.get("cpu_units"),
            memory_mb=capacity.get("memory_mb"),
        )
        epoch = snapshot.get("epoch")
        if isinstance(epoch, bool) or not isinstance(epoch, int) or epoch < 0:
            raise ValueError("scheduler snapshot epoch is invalid")
        scheduler.epoch = epoch
        raw_tasks = snapshot.get("tasks")
        raw_events = snapshot.get("events")
        if not isinstance(raw_tasks, list) or not isinstance(raw_events, list):
            raise TypeError("scheduler snapshot tasks and events must be lists")
        allowed_statuses = {
            "QUEUED", "SCHEDULED", "RUNNING", "CANCELLATION_REQUESTED",
            "COMPLETED", "FAILED", "CANCELLED", "BLOCKED",
        }
        sequences: set[int] = set()
        for raw in raw_tasks:
            if not isinstance(raw, dict):
                raise TypeError("scheduler task snapshot must be an object")
            dependencies = raw.get("dependencies")
            if not isinstance(dependencies, list):
                raise TypeError("scheduler task dependencies must be a list")
            spec = ResearchTaskSpec(
                task_id=raw.get("task_id"),
                question_id=raw.get("question_id"),
                priority=raw.get("priority"),
                estimated_cost=raw.get("estimated_cost"),
                cpu_units=raw.get("cpu_units"),
                memory_mb=raw.get("memory_mb"),
                dependencies=tuple(dependencies),
                max_attempts=raw.get("max_attempts"),
            )
            errors = spec.validate()
            if errors:
                raise ValueError(f"invalid restored task {spec.task_id!r}: {'; '.join(errors)}")
            if spec.task_id in scheduler._tasks:
                raise ValueError("scheduler snapshot contains duplicate task IDs")
            sequence = raw.get("sequence")
            queued_epoch = raw.get("queued_epoch")
            attempts = raw.get("attempts")
            if (
                isinstance(sequence, bool) or not isinstance(sequence, int) or sequence < 0
                or isinstance(queued_epoch, bool) or not isinstance(queued_epoch, int)
                or queued_epoch < 0 or queued_epoch > epoch
                or isinstance(attempts, bool) or not isinstance(attempts, int)
                or attempts < 0 or attempts > spec.max_attempts
            ):
                raise ValueError("scheduler task sequence, queue epoch, or attempts are invalid")
            if sequence in sequences:
                raise ValueError("scheduler task sequence values must be unique")
            sequences.add(sequence)
            status = raw.get("status")
            if status not in allowed_statuses:
                raise ValueError("scheduler task status is invalid")
            actual_cost = raw.get("actual_cost")
            if (
                isinstance(actual_cost, bool) or not isinstance(actual_cost, (int, float))
                or not math.isfinite(actual_cost) or actual_cost < 0
            ):
                raise ValueError("scheduler task actual_cost is invalid")
            last_error = raw.get("last_error")
            cancellation_reason = raw.get("cancellation_reason")
            if last_error is not None and not isinstance(last_error, str):
                raise ValueError("scheduler task last_error is invalid")
            if cancellation_reason is not None and not isinstance(cancellation_reason, str):
                raise ValueError("scheduler task cancellation_reason is invalid")
            reservation = raw.get("reservation", {})
            if not isinstance(reservation, dict):
                raise TypeError("scheduler task reservation must be an object")
            active = status in {"SCHEDULED", "RUNNING", "CANCELLATION_REQUESTED"}
            if active:
                if set(reservation) != {"estimated_cost", "cpu_units", "memory_mb"}:
                    raise ValueError("active scheduler task has an incomplete reservation")
                if (
                    reservation.get("estimated_cost") != float(spec.estimated_cost)
                    or reservation.get("cpu_units") != spec.cpu_units
                    or reservation.get("memory_mb") != spec.memory_mb
                ):
                    raise ValueError("scheduler reservation does not match task specification")
                scheduler._reservations[spec.task_id] = dict(reservation)
            elif reservation:
                raise ValueError("inactive scheduler task must not retain a reservation")
            recovery_required = raw.get("recovery_required", False)
            if type(recovery_required) is not bool:
                raise ValueError("scheduler recovery_required flag must be boolean")
            task = _Task(
                spec=spec, sequence=sequence, queued_epoch=queued_epoch,
                status=status, attempts=attempts, actual_cost=float(actual_cost),
                last_error=last_error, cancellation_reason=cancellation_reason,
                recovery_required=recovery_required,
            )
            scheduler._tasks[spec.task_id] = task
        if sequences != set(range(len(raw_tasks))):
            raise ValueError("scheduler task sequence values must be contiguous")
        for task in scheduler._tasks.values():
            if any(dep not in scheduler._tasks for dep in task.spec.dependencies):
                raise ValueError("scheduler task references an unknown dependency")
        graph = {key: task.spec.dependencies for key, task in scheduler._tasks.items()}
        visiting: set[str] = set()
        visited: set[str] = set()

        def visit(task_id: str) -> None:
            if task_id in visiting:
                raise ValueError("scheduler snapshot dependencies contain a cycle")
            if task_id in visited:
                return
            visiting.add(task_id)
            for dependency in graph[task_id]:
                visit(dependency)
            visiting.remove(task_id)
            visited.add(task_id)

        for task_id in graph:
            visit(task_id)
        if any(not isinstance(event, dict) for event in raw_events):
            raise TypeError("scheduler snapshot event must be an object")
        scheduler._events = [dict(event) for event in raw_events]
        if len(scheduler._events) != snapshot.get("event_count") or not scheduler.audit_is_valid():
            raise ValueError("scheduler event audit is invalid")
        reserved = snapshot.get("reserved")
        actual_reserved = {
            "slots": scheduler.active_slots, "cost": scheduler.reserved_cost,
            "cpu_units": scheduler.reserved_cpu, "memory_mb": scheduler.reserved_memory_mb,
        }
        if not isinstance(reserved, dict):
            raise TypeError("scheduler reserved resource summary must be an object")
        for key, value in actual_reserved.items():
            supplied = reserved.get(key)
            if (
                isinstance(supplied, bool) or not isinstance(supplied, (int, float))
                or not math.isfinite(supplied) or abs(float(supplied) - float(value)) > 1e-9
            ):
                raise ValueError("scheduler reserved resource summary does not match reservations")
        if (
            scheduler.active_slots > scheduler.max_parallel_tasks
            or scheduler.reserved_cpu > scheduler.cpu_capacity
            or scheduler.reserved_memory_mb > scheduler.memory_capacity_mb
        ):
            raise ValueError("scheduler reservations exceed configured capacity")
        if mark_interrupted:
            for task in scheduler._tasks.values():
                if (
                    task.status in {"SCHEDULED", "RUNNING", "CANCELLATION_REQUESTED"}
                    and not task.recovery_required
                ):
                    task.recovery_required = True
                    scheduler._record("TASK_REQUIRES_EXPLICIT_RECOVERY", {
                        "task_id": task.spec.task_id, "previous_status": task.status,
                    })
        return scheduler

    @_synchronized
    def audit_is_valid(self) -> bool:
        previous = "0" * 64
        for index, event in enumerate(self._events):
            payload = {key: value for key, value in event.items() if key != "event_digest"}
            if event.get("sequence") != index or event.get("previous_digest") != previous:
                return False
            if event.get("event_digest") != _digest(payload):
                return False
            previous = event["event_digest"]
        return True

    def _get(self, task_id: str) -> _Task:
        try:
            return self._tasks[task_id]
        except KeyError as exc:
            raise KeyError(f"unknown task {task_id!r}") from exc

    @staticmethod
    def _validate_actual_cost(value: float) -> float:
        if (isinstance(value, bool) or not isinstance(value, (int, float))
                or not math.isfinite(value) or value < 0):
            raise ValueError("actual_cost must be finite and non-negative")
        return float(value)

    def _release(self, task_id: str) -> dict[str, float | int]:
        try:
            return self._reservations.pop(task_id)
        except KeyError as exc:
            raise ValueError("active task has no resource reservation") from exc

    def _record(self, event_type: str, payload: dict[str, Any]) -> None:
        event = {
            "sequence": len(self._events), "event_type": event_type,
            "payload": json.loads(_canonical(payload)),
            "previous_digest": self._events[-1]["event_digest"] if self._events else "0" * 64,
        }
        event["event_digest"] = _digest(event)
        self._events.append(event)
