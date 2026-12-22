"""Controlled orchestration of statement-bound mathematical research executions.

The engine orders explicitly supplied candidate tasks, checks exact statement and
claim bindings, invokes only the injected prover runner, and appends immutable
execution evidence. It does not generate proofs or promote mathematical claims.
"""
from dataclasses import asdict, dataclass
import hashlib
import json
import re
from typing import Sequence

from .execution_evidence_registry import (
    CandidateExecutionBinding, ExecutionEvidenceRegistry, append_execution,
    validate_execution_registry,
)
from .formal_statement_registry import (
    FormalStatementRegistry, validate_statement_registry,
)
from .proof_registry import ProofRegistry
from .proof_search_execution import (
    ProofSearchExecution, ProofSearchRequest, Runner, execute_proof_search,
)


@dataclass(frozen=True)
class ResearchExecutionTask:
    task_id: str
    claim_id: str
    statement_id: str
    statement_version: int
    request: ProofSearchRequest
    depends_on: tuple[str, ...] = ()


@dataclass(frozen=True)
class TaskExecutionResult:
    task_id: str
    status: str
    dependency_ids: tuple[str, ...]
    execution_result_sha256: str = ""
    evidence_id: str = ""
    reason: str = ""


@dataclass(frozen=True)
class MathematicalResearchExecutionReport:
    task_results: tuple[TaskExecutionResult, ...]
    execution_registry: ExecutionEvidenceRegistry
    proof_validity: str
    claim_state_mutated: bool
    report_sha256: str


TASK_STATUSES = frozenset({"EXECUTED", "NOT_RUN", "TIMED_OUT", "FAILED", "BLOCKED"})


def _digest(value: object) -> str:
    return hashlib.sha256(json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
    ).encode("utf-8")).hexdigest()


def _validate_task(task: ResearchExecutionTask) -> None:
    if not isinstance(task, ResearchExecutionTask):
        raise ValueError("tasks must be ResearchExecutionTask records")
    for field in ("task_id", "claim_id", "statement_id"):
        value = getattr(task, field)
        if not isinstance(value, str) or not value.strip():
            raise ValueError(field + " is required")
    if isinstance(task.statement_version, bool) or not isinstance(task.statement_version, int) or task.statement_version < 1:
        raise ValueError("statement_version must be a positive integer")
    if not isinstance(task.depends_on, tuple) or any(not isinstance(x, str) or not x.strip() for x in task.depends_on):
        raise ValueError("depends_on must be a tuple of non-empty task IDs")
    if len(task.depends_on) != len(set(task.depends_on)):
        raise ValueError("task dependencies must be unique")
    request = task.request
    if not isinstance(request, ProofSearchRequest):
        raise ValueError("request must be ProofSearchRequest")
    if not re.fullmatch(r"[0-9a-f]{64}", request.source_sha256):
        raise ValueError("request source digest must be lowercase SHA-256")


def order_research_tasks(tasks: Sequence[ResearchExecutionTask]) -> tuple[ResearchExecutionTask, ...]:
    """Return deterministic topological order; reject unknown IDs and cycles."""
    if not tasks:
        raise ValueError("at least one research task is required")
    for task in tasks:
        _validate_task(task)
    by_id = {task.task_id: task for task in tasks}
    if len(by_id) != len(tasks):
        raise ValueError("task IDs must be unique")
    for task in tasks:
        if task.task_id in task.depends_on:
            raise ValueError("a task cannot depend on itself")
        unknown = set(task.depends_on) - set(by_id)
        if unknown:
            raise ValueError("unknown task dependencies: " + ", ".join(sorted(unknown)))
    remaining = {key: set(task.depends_on) for key, task in by_id.items()}
    ordered = []
    while remaining:
        ready = sorted(key for key, deps in remaining.items() if not deps)
        if not ready:
            raise ValueError("research task dependency cycle detected")
        for task_id in ready:
            ordered.append(by_id[task_id])
            remaining.pop(task_id)
        for deps in remaining.values():
            deps.difference_update(ready)
    return tuple(ordered)


def execute_mathematical_research_plan(
    tasks: Sequence[ResearchExecutionTask],
    *,
    statement_registry: FormalStatementRegistry,
    proof_registry: ProofRegistry,
    execution_registry: ExecutionEvidenceRegistry | None = None,
    runner: Runner | None = None,
) -> MathematicalResearchExecutionReport:
    """Execute tasks in dependency order through the existing injected runner.

    Only a prior task with runner-reported EXECUTED status unlocks dependents.
    NOT_RUN, timeout, and failure are retained as execution evidence and block
    downstream work. A successful runner exit is not authenticated proof.
    """
    ordered = order_research_tasks(tasks)
    validate_statement_registry(statement_registry)
    errors = proof_registry.validate()
    if errors:
        raise ValueError("invalid proof registry: " + "; ".join(errors))
    registry = execution_registry or ExecutionEvidenceRegistry()
    results: list[TaskExecutionResult] = []
    statuses: dict[str, str] = {}

    for task in ordered:
        failed_dependencies = tuple(
            dep for dep in task.depends_on if statuses.get(dep) != "EXECUTED"
        )
        if failed_dependencies:
            statuses[task.task_id] = "BLOCKED"
            results.append(TaskExecutionResult(
                task_id=task.task_id, status="BLOCKED",
                dependency_ids=task.depends_on,
                reason="Dependencies did not complete successfully: " + ", ".join(failed_dependencies),
            ))
            continue

        request = task.request
        statement = next((
            item for item in statement_registry.versions
            if item.statement_id == task.statement_id
            and item.version == task.statement_version
            and item.problem_id == request.problem_id
        ), None)
        if statement is None or statement.status != "REGISTERED":
            raise ValueError("task must bind to an active registered statement version: " + task.task_id)
        if request.statement != statement.statement_text:
            raise ValueError("request statement does not exactly match registered statement: " + task.task_id)
        if request.source_sha256 != statement.source_sha256:
            raise ValueError("request source digest does not match registered statement: " + task.task_id)

        claim = next((item for item in proof_registry.claims if item.id == task.claim_id), None)
        if claim is None or claim.statement != statement.statement_text:
            raise ValueError("task claim does not match the registered statement: " + task.task_id)
        if claim.id.split(":", 1)[0] != request.problem_id and request.problem_id not in claim.provenance:
            raise ValueError("claim provenance does not establish problem identity: " + task.task_id)

        binding = CandidateExecutionBinding(
            candidate_id=request.candidate_id, claim_id=task.claim_id,
            problem_id=request.problem_id, statement=statement.statement_text,
            source_sha256=statement.source_sha256,
        )
        execution = execute_proof_search(request, runner)
        try:
            registry = append_execution(registry, proof_registry, binding, execution)
            status = execution.status
            evidence_id = "execution-" + execution.result_sha256
            reason = ("Runner-reported exit success only; proof validity remains NOT_VERIFIED."
                      if status == "EXECUTED" else status)
        except ValueError as exc:
            status = "FAILED"
            evidence_id = ""
            reason = "Execution evidence was rejected by the append-only registry: " + str(exc)
        statuses[task.task_id] = status
        results.append(TaskExecutionResult(
            task_id=task.task_id, status=status,
            dependency_ids=task.depends_on,
            execution_result_sha256=execution.result_sha256,
            evidence_id=evidence_id,
            reason=reason,
        ))

    payload = {
        "task_results": [asdict(item) for item in results],
        "execution_registry": [
            {
                "evidence_id": entry.evidence_id,
                "candidate_id": entry.binding.candidate_id,
                "claim_id": entry.binding.claim_id,
                "problem_id": entry.binding.problem_id,
                "statement_sha256": entry.execution.statement_sha256,
                "source_sha256": entry.execution.source_sha256,
                "status": entry.execution.status,
                "result_sha256": entry.execution.result_sha256,
            } for entry in registry.entries
        ],
        "proof_validity": "NOT_VERIFIED",
        "claim_state_mutated": False,
    }
    return MathematicalResearchExecutionReport(
        task_results=tuple(results), execution_registry=registry,
        proof_validity="NOT_VERIFIED", claim_state_mutated=False,
        report_sha256=_digest(payload),
    )


def validate_mathematical_research_execution_report(
    report: MathematicalResearchExecutionReport,
) -> None:
    if not isinstance(report, MathematicalResearchExecutionReport):
        raise ValueError("MathematicalResearchExecutionReport required")
    if report.proof_validity != "NOT_VERIFIED" or report.claim_state_mutated is not False:
        raise ValueError("execution report cannot promote proof validity or mutate claims")
    validate_execution_registry(report.execution_registry)
    if any(item.status not in TASK_STATUSES for item in report.task_results):
        raise ValueError("unsupported task status")
    task_ids = [item.task_id for item in report.task_results]
    if len(task_ids) != len(set(task_ids)):
        raise ValueError("task result IDs must be unique")
    evidence_ids = {entry.evidence_id for entry in report.execution_registry.entries}
    for item in report.task_results:
        if item.status == "BLOCKED" and (item.execution_result_sha256 or item.evidence_id):
            raise ValueError("blocked task cannot claim execution evidence")
        if item.evidence_id and item.evidence_id not in evidence_ids:
            raise ValueError("task result references missing execution evidence")
    payload = {
        "task_results": [asdict(item) for item in report.task_results],
        "execution_registry": [
            {
                "evidence_id": entry.evidence_id,
                "candidate_id": entry.binding.candidate_id,
                "claim_id": entry.binding.claim_id,
                "problem_id": entry.binding.problem_id,
                "statement_sha256": entry.execution.statement_sha256,
                "source_sha256": entry.execution.source_sha256,
                "status": entry.execution.status,
                "result_sha256": entry.execution.result_sha256,
            } for entry in report.execution_registry.entries
        ],
        "proof_validity": "NOT_VERIFIED",
        "claim_state_mutated": False,
    }
    if report.report_sha256 != _digest(payload):
        raise ValueError("research execution report digest mismatch")
