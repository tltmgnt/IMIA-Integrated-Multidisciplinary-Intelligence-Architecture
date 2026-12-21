"""Deterministic bounded task orchestration; callables are supplied by the host."""
from dataclasses import dataclass
from typing import Callable, Any

@dataclass(frozen=True)
class Task:
    task_id: str
    agent_role: str
    depends_on: tuple[str, ...] = ()
    payload: dict[str, Any] | None = None

@dataclass(frozen=True)
class AgentSpec:
    role: str
    execute: Callable[[dict[str, Any], dict[str, Any]], dict[str, Any]]

class Orchestrator:
    def __init__(self, agents: list[AgentSpec], *, max_tasks: int = 100):
        self.agents = {a.role: a for a in agents}
        self.max_tasks = max_tasks

    def run(self, tasks: list[Task]) -> dict[str, dict[str, Any]]:
        if len(tasks) > self.max_tasks: raise ValueError("task budget exceeded")
        by_id = {t.task_id: t for t in tasks}
        if len(by_id) != len(tasks): raise ValueError("task IDs must be unique")
        for t in tasks:
            if t.agent_role not in self.agents: raise ValueError(f"unknown agent role: {t.agent_role}")
            if not set(t.depends_on) <= set(by_id): raise ValueError(f"unknown dependency in {t.task_id}")
        results: dict[str, dict[str, Any]] = {}
        pending = list(tasks)
        while pending:
            ready = [t for t in pending if set(t.depends_on) <= set(results)]
            if not ready: raise ValueError("dependency cycle detected")
            for task in ready:
                context = {dep: results[dep] for dep in task.depends_on}
                output = self.agents[task.agent_role].execute(task.payload or {}, context)
                if not isinstance(output, dict): raise TypeError("agent output must be a dictionary")
                results[task.task_id] = output
                pending.remove(task)
        return results
