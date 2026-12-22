"""Portfolio-scale assessment of independently reproduced proof obligations.

Consumes already authenticated kernel replay records; it does not launch Lean.
Every reachable obligation must have at least two confirmed replay records from
distinct declared replay runners and environments.
"""
from dataclasses import asdict, dataclass
import hashlib
import json
from typing import Iterable

from .independent_kernel_replay import (
    IndependentReplayRecord, IndependentReplayRegistry,
    validate_independent_replay_registry,
)
from .proof_obligation_closure import (
    ObligationSpec, ProofObligationClosureReport,
    validate_obligation_closure_report,
)

def _canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False, default=str).encode("utf-8")
def _digest(value):
    return hashlib.sha256(_canonical(value)).hexdigest()
def _required(value, name):
    if not isinstance(value, str) or not value.strip(): raise ValueError(name + " is required")

@dataclass(frozen=True)
class ObligationReproductionResult:
    obligation_id: str
    replay_ids: tuple[str, ...]
    runner_ids: tuple[str, ...]
    environment_ids: tuple[str, ...]
    confirmed_count: int
    rejected_count: int
    mismatch_count: int
    inconclusive_count: int
    decision: str
    result_sha256: str

@dataclass(frozen=True)
class IndependentReproductionPortfolio:
    portfolio_id: str
    claim_id: str
    closure_report_sha256: str
    obligation_results: tuple[ObligationReproductionResult, ...]
    reachable_obligation_count: int
    reproduced_obligation_count: int
    blocked_obligation_count: int
    replay_record_count: int
    decision: str
    report_sha256: str
    proof_validity: str = "NOT_VERIFIED"
    theorem_resolution: str = "NOT_ASSESSED"
    claim_state_mutated: bool = False

def assess_independent_reproduction_portfolio(
    portfolio_id: str,
    obligations: Iterable[ObligationSpec],
    closure_report: ProofObligationClosureReport,
    replay_registry: IndependentReplayRegistry,
    assignments: dict[str, tuple[str, ...]],
    *,
    minimum_replays: int = 2,
) -> IndependentReproductionPortfolio:
    """Require multiple distinct, confirmed replay environments per obligation."""
    _required(portfolio_id, "portfolio_id")
    validate_obligation_closure_report(closure_report)
    validate_independent_replay_registry(replay_registry)
    if isinstance(minimum_replays, bool) or not isinstance(minimum_replays, int) or not 2 <= minimum_replays <= 10:
        raise ValueError("minimum_replays must be between 2 and 10")
    rows = tuple(obligations)
    for item in rows: item.validate()
    by_id = {x.obligation_id: x for x in rows}
    if len(by_id) != len(rows): raise ValueError("duplicate obligation ID")
    if closure_report.claim_id not in {x.claim_id for x in rows}:
        raise ValueError("closure claim does not match obligation registry")
    reachable = tuple(closure_report.reachable_obligations)
    if not reachable or set(reachable) - set(by_id):
        raise ValueError("closure references missing obligations")
    if set(assignments) != set(reachable):
        raise ValueError("every reachable obligation needs an explicit replay assignment")
    if any(not isinstance(ids, tuple) or len(ids) != len(set(ids)) for ids in assignments.values()):
        raise ValueError("replay assignments must be unique tuples")
    registry = {x.replay_id: x for x in replay_registry.records}
    assigned_ids = [rid for oid in reachable for rid in assignments[oid]]
    if len(assigned_ids) != len(set(assigned_ids)):
        raise ValueError("a replay record cannot be reused across obligations")
    if set(assigned_ids) != set(registry):
        raise ValueError("every registry replay record must be assigned exactly once")
    results = []
    for oid in reachable:
        spec = by_id[oid]
        ids = assignments[oid]
        records = [registry[rid] for rid in ids]
        if len(records) < minimum_replays:
            raise ValueError(f"obligation {oid!r} has fewer than {minimum_replays} replay records")
        for record in records:
            if (record.statement_id, record.statement_version, record.source_sha256) != (
                spec.statement_id, spec.statement_version, spec.source_sha256
            ):
                raise ValueError("replay record does not match exact obligation statement/source")
            if record.status not in {"INDEPENDENT_REPLAY_CONFIRMED", "REPLAY_REJECTED",
                                     "REPLAY_MISMATCH", "REPLAY_INCONCLUSIVE"}:
                raise ValueError("unsupported replay status")
        runner_ids = tuple(sorted({x.replay_runner_id for x in records if x.replay_runner_id}))
        environment_ids = tuple(sorted({x.environment_id for x in records if x.environment_id}))
        if len(runner_ids) != len(records) or len(environment_ids) != len(records):
            raise ValueError("each replay must identify a distinct runner and environment")
        confirmed = sum(x.status == "INDEPENDENT_REPLAY_CONFIRMED" for x in records)
        rejected = sum(x.status == "REPLAY_REJECTED" for x in records)
        mismatch = sum(x.status == "REPLAY_MISMATCH" for x in records)
        inconclusive = sum(x.status == "REPLAY_INCONCLUSIVE" for x in records)
        decision = ("MULTI_ENVIRONMENT_REPRODUCTION_CONFIRMED_REQUIRES_FINAL_PROOF_REVIEW"
                    if confirmed == len(records) and confirmed >= minimum_replays
                    else "INDEPENDENT_REPRODUCTION_FAILED_OR_INCONSISTENT"
                    if rejected or mismatch else "INDEPENDENT_REPRODUCTION_INCOMPLETE")
        payload = {"obligation_id": oid, "replay_ids": ids,
                   "runner_ids": runner_ids, "environment_ids": environment_ids,
                   "confirmed_count": confirmed, "rejected_count": rejected,
                   "mismatch_count": mismatch, "inconclusive_count": inconclusive,
                   "decision": decision}
        results.append(ObligationReproductionResult(
            oid, ids, runner_ids, environment_ids, confirmed, rejected, mismatch,
            inconclusive, decision, _digest(payload)))
    reproduced = sum(x.decision == "MULTI_ENVIRONMENT_REPRODUCTION_CONFIRMED_REQUIRES_FINAL_PROOF_REVIEW" for x in results)
    blocked = len(results) - reproduced
    decision = ("PORTFOLIO_REPRODUCED_INDEPENDENTLY_REQUIRES_FINAL_PROOF_REVIEW"
                if results and blocked == 0 else "PORTFOLIO_INDEPENDENT_REPRODUCTION_BLOCKED")
    payload = {
        "portfolio_id": portfolio_id, "claim_id": closure_report.claim_id,
        "closure_report_sha256": closure_report.report_sha256,
        "obligation_results": [asdict(x) for x in results],
        "reachable_obligation_count": len(results),
        "reproduced_obligation_count": reproduced, "blocked_obligation_count": blocked,
        "replay_record_count": len(assigned_ids), "decision": decision,
        "proof_validity": "NOT_VERIFIED", "theorem_resolution": "NOT_ASSESSED",
        "claim_state_mutated": False,
    }
    report = IndependentReproductionPortfolio(
        portfolio_id, closure_report.claim_id, closure_report.report_sha256,
        tuple(results), len(results), reproduced, blocked, len(assigned_ids),
        decision, _digest(payload))
    validate_independent_reproduction_portfolio(report)
    return report

def validate_independent_reproduction_portfolio(report: IndependentReproductionPortfolio) -> None:
    if not isinstance(report, IndependentReproductionPortfolio):
        raise ValueError("IndependentReproductionPortfolio required")
    if (report.proof_validity, report.theorem_resolution, report.claim_state_mutated) != (
        "NOT_VERIFIED", "NOT_ASSESSED", False
    ):
        raise ValueError("reproduction evidence cannot promote theorem state")
    if report.reachable_obligation_count != len(report.obligation_results):
        raise ValueError("reachable obligation count mismatch")
    if report.reproduced_obligation_count != sum(
        x.decision == "MULTI_ENVIRONMENT_REPRODUCTION_CONFIRMED_REQUIRES_FINAL_PROOF_REVIEW"
        for x in report.obligation_results
    ):
        raise ValueError("reproduced obligation count mismatch")
    if report.blocked_obligation_count != report.reachable_obligation_count - report.reproduced_obligation_count:
        raise ValueError("blocked obligation count mismatch")
    for item in report.obligation_results:
        payload = {"obligation_id": item.obligation_id, "replay_ids": item.replay_ids,
                   "runner_ids": item.runner_ids, "environment_ids": item.environment_ids,
                   "confirmed_count": item.confirmed_count, "rejected_count": item.rejected_count,
                   "mismatch_count": item.mismatch_count, "inconclusive_count": item.inconclusive_count,
                   "decision": item.decision}
        if _digest(payload) != item.result_sha256:
            raise ValueError("obligation reproduction digest mismatch")
        if len(item.runner_ids) != len(item.replay_ids) or len(item.environment_ids) != len(item.replay_ids):
            raise ValueError("replay runner/environment uniqueness mismatch")
    expected = ("PORTFOLIO_REPRODUCED_INDEPENDENTLY_REQUIRES_FINAL_PROOF_REVIEW"
                if report.reachable_obligation_count and report.blocked_obligation_count == 0
                else "PORTFOLIO_INDEPENDENT_REPRODUCTION_BLOCKED")
    if report.decision != expected: raise ValueError("portfolio decision mismatch")
    payload = {k: v for k, v in asdict(report).items() if k != "report_sha256"}
    if _digest(payload) != report.report_sha256: raise ValueError("portfolio report digest mismatch")
