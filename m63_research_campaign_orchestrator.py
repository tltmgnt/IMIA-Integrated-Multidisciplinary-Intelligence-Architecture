"""M63: bounded, evidence-aware research campaign orchestration.

M63 converts supplied M61/M62 findings into prioritized follow-up tasks and can
invoke only a caller-injected runner under explicit task and budget limits.
It does not execute arbitrary generated code, assert scientific truth, or
promote claims. All inputs and runner outputs remain caller-attributed.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
import json
import sqlite3
from pathlib import Path
from typing import Callable, Iterable, Optional


@dataclass(frozen=True)
class Finding:
    finding_id: str
    source_milestone: str
    category: str
    description: str
    provenance_ids: tuple[str, ...] = ()


@dataclass(frozen=True)
class CampaignPolicy:
    max_tasks: int = 10
    max_execution_units: int = 10
    allowed_categories: tuple[str, ...] = (
        "generalization_failure", "adversarial_failure",
        "discrepancy", "reproduction_gap",
    )
    stop_on_runner_error: bool = False


@dataclass(frozen=True)
class ResearchTask:
    task_id: str
    finding_id: str
    category: str
    objective: str
    rationale: str
    priority: int
    required_evidence: tuple[str, ...]
    provenance_ids: tuple[str, ...]


@dataclass(frozen=True)
class CampaignResult:
    campaign_id: str
    status: str
    planned_tasks: int
    attempted_tasks: int
    completed_tasks: int
    failed_tasks: int
    remaining_budget: int
    task_results: tuple[dict, ...]
    limitations: tuple[str, ...]


class ResearchCampaignOrchestrator:
    """Plan and optionally execute follow-up research through an injected runner."""

    PRIORITY = {
        "adversarial_failure": 100,
        "generalization_failure": 90,
        "reproduction_gap": 80,
        "discrepancy": 70,
    }

    def __init__(self, database_path: str | Path = ":memory:") -> None:
        self.database_path = str(database_path)
        with self._connect() as db:
            db.execute("""
                CREATE TABLE IF NOT EXISTS campaigns (
                    sequence INTEGER PRIMARY KEY AUTOINCREMENT,
                    campaign_id TEXT NOT NULL UNIQUE,
                    status TEXT NOT NULL,
                    payload TEXT NOT NULL
                )
            """)

    def _connect(self):
        db = sqlite3.connect(self.database_path)
        db.row_factory = sqlite3.Row
        return db

    @staticmethod
    def _validate_findings(findings: Iterable[Finding]) -> list[Finding]:
        rows = list(findings)
        seen = set()
        for item in rows:
            if not isinstance(item, Finding):
                raise TypeError("findings must contain Finding records")
            for name in ("finding_id", "source_milestone", "category", "description"):
                if not getattr(item, name).strip():
                    raise ValueError(f"{name} must be non-empty")
            if item.finding_id in seen:
                raise ValueError("finding_id values must be unique")
            seen.add(item.finding_id)
        return rows

    def plan(
        self,
        campaign_id: str,
        findings: Iterable[Finding],
        policy: CampaignPolicy = CampaignPolicy(),
    ) -> tuple[ResearchTask, ...]:
        if not campaign_id.strip():
            raise ValueError("campaign_id must be non-empty")
        if policy.max_tasks < 0 or policy.max_execution_units < 0:
            raise ValueError("task and execution budgets must be non-negative")
        if not policy.allowed_categories:
            raise ValueError("at least one task category must be allowed")
        if any(not x.strip() for x in policy.allowed_categories):
            raise ValueError("allowed categories must be non-empty strings")

        accepted = [
            f for f in self._validate_findings(findings)
            if f.category in policy.allowed_categories
        ]
        accepted.sort(key=lambda f: (-self.PRIORITY.get(f.category, 0), f.finding_id))
        tasks = []
        for finding in accepted[:policy.max_tasks]:
            category = finding.category
            if category == "adversarial_failure":
                objective = "Design a targeted challenge that isolates the reported adversarial failure."
            elif category == "generalization_failure":
                objective = "Collect new holdout observations around the reported domain or condition failure."
            elif category == "reproduction_gap":
                objective = "Obtain a separately documented reproduction attempt for the reported result."
            else:
                objective = "Design a discriminating experiment for the reported unexplained discrepancy."
            tasks.append(ResearchTask(
                task_id=f"{campaign_id}-task-{len(tasks)+1:03d}",
                finding_id=finding.finding_id,
                category=category,
                objective=objective,
                rationale=finding.description,
                priority=self.PRIORITY.get(category, 0),
                required_evidence=(
                    "pre-registered objective and success/failure criteria",
                    "input data and versioned method identifiers",
                    "raw outputs, exceptions, and negative results",
                    "provenance identifiers and execution environment",
                    "independent review before any claim-state change",
                ),
                provenance_ids=finding.provenance_ids,
            ))
        return tuple(tasks)

    def run(
        self,
        campaign_id: str,
        findings: Iterable[Finding],
        runner: Optional[Callable[[ResearchTask], dict]] = None,
        policy: CampaignPolicy = CampaignPolicy(),
    ) -> CampaignResult:
        findings = self._validate_findings(findings)
        tasks = self.plan(campaign_id, findings, policy)
        budget = min(policy.max_execution_units, len(tasks))
        results = []
        attempted = completed = failed = 0
        for task in tasks[:budget]:
            if runner is None:
                results.append({
                    "task_id": task.task_id, "status": "PLANNED",
                    "output": None, "error": None,
                })
                continue
            attempted += 1
            try:
                output = runner(task)
                if not isinstance(output, dict):
                    raise TypeError("runner must return a dictionary")
                # JSON round-trip ensures persisted output is serializable and detached.
                safe_output = json.loads(json.dumps(output, sort_keys=True, allow_nan=False))
                results.append({
                    "task_id": task.task_id, "status": "COMPLETED",
                    "output": safe_output, "error": None,
                })
                completed += 1
            except Exception as exc:  # record failures as evidence; never silently discard
                results.append({
                    "task_id": task.task_id, "status": "FAILED",
                    "output": None, "error": f"{type(exc).__name__}: {exc}",
                })
                failed += 1
                if policy.stop_on_runner_error:
                    break

        if runner is None:
            status = "PLANNED"
        elif failed and completed:
            status = "PARTIAL"
        elif failed:
            status = "FAILED"
        elif attempted < len(tasks):
            status = "BUDGET_EXHAUSTED"
        else:
            status = "EXECUTED"
        limitations = (
            "Findings, categories, provenance IDs, and priority mapping are caller-supplied.",
            "The injected runner is trusted caller code; this orchestrator provides no sandbox.",
            "Runner completion is not scientific validation, independent reproduction, or proof.",
            "No claim lifecycle or assurance state is changed by campaign execution.",
        )
        result = CampaignResult(
            campaign_id=campaign_id, status=status, planned_tasks=len(tasks),
            attempted_tasks=attempted, completed_tasks=completed,
            failed_tasks=failed, remaining_budget=max(0, budget-attempted),
            task_results=tuple(results), limitations=limitations,
        )
        payload = {
            "result": asdict(result),
            "policy": asdict(policy),
            "findings": [asdict(f) for f in findings],
            "tasks": [asdict(t) for t in tasks],
        }
        with self._connect() as db:
            db.execute(
                "INSERT INTO campaigns(campaign_id,status,payload) VALUES(?,?,?)",
                (campaign_id, status,
                 json.dumps(payload, sort_keys=True, allow_nan=False)),
            )
        return result

    def history(self) -> list[dict]:
        with self._connect() as db:
            rows = db.execute("SELECT payload FROM campaigns ORDER BY sequence").fetchall()
        return [json.loads(row["payload"]) for row in rows]
