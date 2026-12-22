"""Bounded orchestration of reviewed Lean tactic/formalization candidates.

Searches caller-supplied, source-bound alternatives with the existing Lean runner.
It does not synthesize tactic code or promote a Lean result to theorem acceptance.
"""
from dataclasses import asdict, dataclass
import hashlib
import json
import re
from typing import Any, Callable, Iterable

from .g6_candidate_execution import execute_candidate, verify_candidate_record

_SHA = re.compile(r"^[0-9a-f]{64}$")
_STATUSES = {"LEAN_ACCEPTED", "LEAN_REJECTED", "TIMEOUT"}
_CANDIDATE_STATES = {"LEAN_ACCEPTED", "LEAN_REJECTED", "TIMEOUT", "NOT_RUN_BUDGET", "NOT_RUN_AFTER_ACCEPTANCE"}

def _canonical(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False, default=str).encode("utf-8")
def _digest(value: Any) -> str:
    return hashlib.sha256(_canonical(value)).hexdigest()
def _required(value: Any, name: str) -> None:
    if not isinstance(value, str) or not value.strip(): raise ValueError(name + " is required")
def _sha(value: Any, name: str) -> None:
    if not isinstance(value, str) or not _SHA.fullmatch(value): raise ValueError(name + " must be lowercase SHA-256")

@dataclass(frozen=True)
class LeanTacticCandidate:
    candidate_id: str
    strategy_id: str
    problem_id: str
    statement_id: str
    statement_version: int
    statement_sha256: str
    source_path: str
    source_sha256: str
    project_dir: str
    reviewed_specification: dict[str, Any]
    priority: int
    candidate_sha256: str

    def payload(self):
        return {k: v for k, v in asdict(self).items() if k != "candidate_sha256"}

    def validate(self):
        for name in ("candidate_id", "strategy_id", "problem_id", "statement_id",
                     "source_path", "project_dir"):
            _required(getattr(self, name), name)
        if isinstance(self.statement_version, bool) or not isinstance(self.statement_version, int) or self.statement_version < 1:
            raise ValueError("statement_version must be positive")
        if isinstance(self.priority, bool) or not isinstance(self.priority, int) or self.priority < 0:
            raise ValueError("priority must be a non-negative integer")
        _sha(self.statement_sha256, "statement_sha256")
        _sha(self.source_sha256, "source_sha256")
        spec = self.reviewed_specification
        if not isinstance(spec, dict) or spec.get("schema") != "imia.reviewed-lean-specification.v1":
            raise ValueError("reviewed Lean specification manifest required")
        for name in ("specification_id", "target_claim_id", "theorem_name", "source_path",
                     "source_sha256", "proposition", "reviewer", "reviewed_at", "review_attestation"):
            _required(spec.get(name), "reviewed_specification." + name)
        if spec["source_path"] != self.source_path or spec["source_sha256"] != self.source_sha256:
            raise ValueError("reviewed specification does not bind candidate source")
        if self.candidate_sha256 != _digest(self.payload()):
            raise ValueError("candidate digest mismatch")
        return self

def create_lean_tactic_candidate(*, candidate_id, strategy_id, problem_id,
    statement_id, statement_version, statement_sha256, source_path, source_sha256,
    project_dir, reviewed_specification, priority=0):
    payload = {
        "candidate_id": candidate_id, "strategy_id": strategy_id,
        "problem_id": problem_id, "statement_id": statement_id,
        "statement_version": statement_version, "statement_sha256": statement_sha256,
        "source_path": source_path, "source_sha256": source_sha256,
        "project_dir": project_dir, "reviewed_specification": reviewed_specification,
        "priority": priority,
    }
    result = LeanTacticCandidate(**payload, candidate_sha256=_digest(payload))
    return result.validate()

@dataclass(frozen=True)
class LeanTacticAttempt:
    candidate_id: str
    strategy_id: str
    priority: int
    status: str
    execution_record_sha256: str
    source_sha256: str
    blocker: str
    attempt_sha256: str

@dataclass(frozen=True)
class LeanTacticSearchReport:
    search_id: str
    problem_id: str
    statement_id: str
    statement_version: int
    statement_sha256: str
    ordered_candidate_ids: tuple[str, ...]
    attempts: tuple[LeanTacticAttempt, ...]
    attempted_count: int
    accepted_count: int
    rejected_count: int
    timeout_count: int
    skipped_count: int
    decision: str
    budget_limit: int
    timeout_seconds_per_attempt: int
    report_sha256: str
    proof_validity: str = "NOT_ASSESSED"
    theorem_resolution: str = "NOT_ASSESSED"
    claim_state_mutated: bool = False

def run_lean_tactic_search(search_id: str, candidates: Iterable[LeanTacticCandidate], *,
    max_attempts: int = 8, timeout_seconds_per_attempt: int = 120,
    runner: Callable[..., dict] = execute_candidate) -> LeanTacticSearchReport:
    """Try a bounded, deterministic list of pre-reviewed Lean alternatives."""
    _required(search_id, "search_id")
    if isinstance(max_attempts, bool) or not isinstance(max_attempts, int) or not 1 <= max_attempts <= 100:
        raise ValueError("max_attempts must be 1..100")
    if isinstance(timeout_seconds_per_attempt, bool) or not isinstance(timeout_seconds_per_attempt, int) or not 1 <= timeout_seconds_per_attempt <= 600:
        raise ValueError("timeout_seconds_per_attempt must be 1..600")
    if not callable(runner): raise ValueError("runner must be callable")
    rows = tuple(candidates)
    if not rows: raise ValueError("at least one tactic candidate is required")
    for row in rows: row.validate()
    ids = [x.candidate_id for x in rows]
    if len(ids) != len(set(ids)): raise ValueError("duplicate candidate_id")
    bindings = {(x.problem_id, x.statement_id, x.statement_version, x.statement_sha256) for x in rows}
    if len(bindings) != 1: raise ValueError("all candidates must bind the same exact problem statement")
    ordered = tuple(sorted(rows, key=lambda x: (x.priority, x.strategy_id, x.candidate_id)))
    problem_id, statement_id, version, statement_sha = next(iter(bindings))
    attempts = []
    accepted = False
    for index, candidate in enumerate(ordered):
        if accepted:
            status, record_sha, blocker = "NOT_RUN_AFTER_ACCEPTANCE", "", "earlier candidate received LEAN_ACCEPTED"
        elif index >= max_attempts:
            status, record_sha, blocker = "NOT_RUN_BUDGET", "", "maximum attempt budget exhausted"
        else:
            record = runner(candidate.candidate_id, candidate.source_path,
                project_dir=candidate.project_dir,
                reviewed_specification=candidate.reviewed_specification,
                timeout_seconds=timeout_seconds_per_attempt)
            check = verify_candidate_record(record)
            if not check.get("matches") or check.get("candidate_id") != candidate.candidate_id:
                raise ValueError("execution record integrity/candidate binding failure")
            payload = record["payload"]
            if payload.get("source_sha256") != candidate.source_sha256:
                raise ValueError("execution record source digest mismatch")
            if payload.get("specification_id") != candidate.reviewed_specification["specification_id"]:
                raise ValueError("execution record specification mismatch")
            status = payload.get("status")
            if status not in _STATUSES: raise ValueError("unsupported Lean execution status")
            record_sha = record["sha256"]
            blocker = "" if status == "LEAN_ACCEPTED" else "candidate did not pass Lean execution"
            accepted = status == "LEAN_ACCEPTED"
        base = {"candidate_id": candidate.candidate_id, "strategy_id": candidate.strategy_id,
                "priority": candidate.priority, "status": status,
                "execution_record_sha256": record_sha, "source_sha256": candidate.source_sha256,
                "blocker": blocker}
        attempts.append(LeanTacticAttempt(**base, attempt_sha256=_digest(base)))
    attempted = sum(x.status in _STATUSES for x in attempts)
    accepted_count = sum(x.status == "LEAN_ACCEPTED" for x in attempts)
    rejected_count = sum(x.status == "LEAN_REJECTED" for x in attempts)
    timeout_count = sum(x.status == "TIMEOUT" for x in attempts)
    skipped = len(attempts) - attempted
    decision = ("LEAN_CANDIDATE_ACCEPTED_REQUIRES_PROOF_REVIEW" if accepted_count else
                "SEARCH_EXHAUSTED_WITHOUT_ACCEPTED_CANDIDATE" if skipped == 0 else
                "SEARCH_BUDGET_EXHAUSTED_WITHOUT_ACCEPTED_CANDIDATE")
    payload = {
        "search_id": search_id, "problem_id": problem_id, "statement_id": statement_id,
        "statement_version": version, "statement_sha256": statement_sha,
        "ordered_candidate_ids": tuple(x.candidate_id for x in ordered),
        "attempts": [asdict(x) for x in attempts], "attempted_count": attempted,
        "accepted_count": accepted_count, "rejected_count": rejected_count,
        "timeout_count": timeout_count, "skipped_count": skipped, "decision": decision,
        "budget_limit": max_attempts, "timeout_seconds_per_attempt": timeout_seconds_per_attempt,
        "proof_validity": "NOT_ASSESSED", "theorem_resolution": "NOT_ASSESSED",
        "claim_state_mutated": False,
    }
    report = LeanTacticSearchReport(search_id, problem_id, statement_id, version, statement_sha,
        tuple(x.candidate_id for x in ordered), tuple(attempts), attempted, accepted_count,
        rejected_count, timeout_count, skipped, decision, max_attempts,
        timeout_seconds_per_attempt, _digest(payload))
    validate_lean_tactic_search_report(report)
    return report

def validate_lean_tactic_search_report(report: LeanTacticSearchReport) -> None:
    if not isinstance(report, LeanTacticSearchReport): raise ValueError("LeanTacticSearchReport required")
    if len(report.ordered_candidate_ids) != len(set(report.ordered_candidate_ids)):
        raise ValueError("duplicate ordered candidate IDs")
    if tuple(x.candidate_id for x in report.attempts) != report.ordered_candidate_ids:
        raise ValueError("attempt list does not match candidate order")
    for item in report.attempts:
        if item.status not in _CANDIDATE_STATES: raise ValueError("unsupported attempt state")
        base = {k: v for k, v in asdict(item).items() if k != "attempt_sha256"}
        if _digest(base) != item.attempt_sha256: raise ValueError("attempt digest mismatch")
        if item.status in _STATUSES and not _SHA.fullmatch(item.execution_record_sha256):
            raise ValueError("executed candidate requires execution record digest")
        if item.status not in _STATUSES and item.execution_record_sha256:
            raise ValueError("skipped candidate cannot have execution record")
    attempted = sum(x.status in _STATUSES for x in report.attempts)
    accepted = sum(x.status == "LEAN_ACCEPTED" for x in report.attempts)
    rejected = sum(x.status == "LEAN_REJECTED" for x in report.attempts)
    timeouts = sum(x.status == "TIMEOUT" for x in report.attempts)
    skipped = len(report.attempts) - attempted
    if (report.attempted_count, report.accepted_count, report.rejected_count,
        report.timeout_count, report.skipped_count) != (attempted, accepted, rejected, timeouts, skipped):
        raise ValueError("search aggregate counts mismatch")
    if attempted > report.budget_limit: raise ValueError("search exceeded attempt budget")
    if (report.proof_validity, report.theorem_resolution, report.claim_state_mutated) != ("NOT_ASSESSED", "NOT_ASSESSED", False):
        raise ValueError("tactic search cannot promote proof or theorem state")
    expected = ("LEAN_CANDIDATE_ACCEPTED_REQUIRES_PROOF_REVIEW" if accepted else
                "SEARCH_EXHAUSTED_WITHOUT_ACCEPTED_CANDIDATE" if skipped == 0 else
                "SEARCH_BUDGET_EXHAUSTED_WITHOUT_ACCEPTED_CANDIDATE")
    if report.decision != expected: raise ValueError("search decision/count mismatch")
    payload = {k: v for k, v in asdict(report).items() if k != "report_sha256"}
    if _digest(payload) != report.report_sha256: raise ValueError("search report digest mismatch")
