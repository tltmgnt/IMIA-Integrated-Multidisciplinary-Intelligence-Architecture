"""Coordinated, dependency-ordered scientific claim revalidation."""
from dataclasses import dataclass, asdict
import json
from pathlib import Path

from imia.dependency_impact import reopen_dependents
from imia.governed_evidence import record_assessment


@dataclass
class ReviewTask:
    node_id: str
    claim_id: str
    prerequisites: tuple[str, ...]
    status: str = "pending"
    decision: str = ""
    reviewer: str = ""
    rationale: str = ""


class RevalidationQueue:
    """In-memory queue; callers persist snapshots and retain the controller."""
    def __init__(self, graph, changed, controller, claim_ids, actor):
        self.graph = graph
        self.controller = controller
        self.claim_ids = dict(claim_ids)
        report = reopen_dependents(graph, changed, controller, self.claim_ids, actor)
        affected = set(report["affected"])
        self.tasks = {}
        for node in sorted(affected):
            if node not in self.claim_ids:
                continue
            cid = self.claim_ids[node]
            status = controller.claim(cid)["status"]
            task_status = "pending" if status == "under_review" else "blocked"
            self.tasks[node] = ReviewTask(
                node, cid,
                tuple(p for p in graph.prerequisites(node) if p in affected and p in self.claim_ids),
                task_status, rationale=("Claim must be under review" if task_status == "blocked" else ""))
        self.changed = report["changed"]

    def ready(self):
        """Return pending tasks whose affected prerequisites were supported again."""
        result = []
        for node, task in self.tasks.items():
            if task.status != "pending":
                continue
            if all(self.tasks[p].status == "completed"
                   and self.tasks[p].decision == "supported"
                   for p in task.prerequisites):
                result.append(node)
        return sorted(result)

    def complete(self, node, author, records, assessments, decision, reviewer, rationale):
        """Complete one ready task through the existing evidence assessment gate."""
        if node not in self.tasks:
            raise ValueError("unknown review task")
        task = self.tasks[node]
        if task.status != "pending" or node not in self.ready():
            raise ValueError("task is not ready")
        result = record_assessment(self.controller, task.claim_id, author, records,
                                   assessments, decision, reviewer, rationale)
        task.status = "completed"
        task.decision = decision
        task.reviewer = reviewer
        task.rationale = rationale
        return result

    def snapshot(self):
        """Return a deterministic JSON-native snapshot suitable for round-tripping."""
        tasks = []
        for node in sorted(self.tasks):
            item = asdict(self.tasks[node])
            item["prerequisites"] = list(item["prerequisites"])
            tasks.append(item)
        return {
            "schema_version": 1,
            "changed": list(self.changed),
            "tasks": tasks,
        }

    def save(self, path):
        Path(path).write_text(json.dumps(self.snapshot(), indent=2, sort_keys=True),
                              encoding="utf-8")
