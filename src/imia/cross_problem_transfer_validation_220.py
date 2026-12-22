"""Milestone 220: target-specific validation of cross-problem method transfers.

This module manages experiment plans and reported outcomes. It does not execute
experiments, authenticate evidence, or infer theorem validity from method performance.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, is_dataclass, replace
import hashlib
import json
import math
from typing import Iterable

from imia.cross_problem_knowledge_transfer_219 import (
    KnowledgeTransfer, validate_transfer_ledger, TransferLedger,
)

EXPERIMENT_STATES = frozenset({
    "PLANNED", "RUNNING", "COMPLETED", "INDEPENDENTLY_REPRODUCED",
    "CLOSED", "BLOCKED", "INCONCLUSIVE",
})
OUTCOMES = frozenset({
    "IMPROVED", "NO_IMPROVEMENT", "REGRESSED", "COUNTEREXAMPLE_FOUND", "INCONCLUSIVE",
})


def _nonempty(value: str, field: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} must be a non-empty string")


def _jsonable(value: object) -> object:
    if is_dataclass(value):
        return _jsonable(asdict(value))
    if isinstance(value, tuple):
        return [_jsonable(item) for item in value]
    if isinstance(value, list):
        return [_jsonable(item) for item in value]
    if isinstance(value, dict):
        return {key: _jsonable(item) for key, item in value.items()}
    return value


def _digest(value: object) -> str:
    raw = json.dumps(_jsonable(value), sort_keys=True, separators=(",", ":"),
                     ensure_ascii=False, allow_nan=False).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


@dataclass(frozen=True)
class TransferExperimentPlan:
    experiment_id: str
    transfer_id: str
    target_problem_id: str
    hypothesis: str
    protocol_ref: str
    baseline_definition: str
    success_metric: str
    acceptance_threshold: float
    control_strategy: str
    preregistration_ref: str
    created_at: str

    def validate(self, transfer: KnowledgeTransfer) -> "TransferExperimentPlan":
        transfer.validate()
        for field in ("experiment_id", "transfer_id", "target_problem_id",
                      "hypothesis", "protocol_ref", "baseline_definition",
                      "success_metric", "control_strategy", "preregistration_ref",
                      "created_at"):
            _nonempty(getattr(self, field), field)
        if transfer.state != "ACCEPTED_FOR_REUSE":
            raise ValueError("experiment requires a transfer accepted for method reuse")
        if self.transfer_id != transfer.transfer_id:
            raise ValueError("experiment transfer_id mismatch")
        if self.target_problem_id != transfer.target_problem_id:
            raise ValueError("experiment target does not match transfer target")
        if isinstance(self.acceptance_threshold, bool) or not isinstance(
                self.acceptance_threshold, (int, float)) or not math.isfinite(
                    self.acceptance_threshold):
            raise ValueError("acceptance_threshold must be finite numeric")
        if not 0 <= self.acceptance_threshold <= 1:
            raise ValueError("acceptance_threshold must be in [0, 1]")
        return self


@dataclass(frozen=True)
class TransferExperimentResult:
    experiment_id: str
    outcome: str
    observed_metric: float
    baseline_metric: float
    evidence_ref: str
    counterexample_refs: tuple[str, ...] = ()
    limitations: tuple[str, ...] = ()
    independent_reproduction_ref: str = ""

    def validate(self) -> "TransferExperimentResult":
        _nonempty(self.experiment_id, "experiment_id")
        _nonempty(self.evidence_ref, "evidence_ref")
        if self.outcome not in OUTCOMES:
            raise ValueError("unsupported experiment outcome")
        for field in ("observed_metric", "baseline_metric"):
            value = getattr(self, field)
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
                raise ValueError(f"{field} must be finite numeric")
        if not isinstance(self.counterexample_refs, tuple) or any(
                not isinstance(x, str) or not x.strip() for x in self.counterexample_refs):
            raise ValueError("counterexample_refs must be non-empty strings")
        if not isinstance(self.limitations, tuple) or any(
                not isinstance(x, str) or not x.strip() for x in self.limitations):
            raise ValueError("limitations must be non-empty strings")
        if self.outcome == "COUNTEREXAMPLE_FOUND" and not self.counterexample_refs:
            raise ValueError("counterexample outcome requires at least one counterexample reference")
        if not isinstance(self.independent_reproduction_ref, str):
            raise ValueError("independent_reproduction_ref must be a string")
        return self


@dataclass(frozen=True)
class TransferExperimentRecord:
    plan: TransferExperimentPlan
    state: str
    result: TransferExperimentResult | None
    record_sha256: str


@dataclass(frozen=True)
class TransferValidationPortfolio:
    records: tuple[TransferExperimentRecord, ...]
    outcome_counts: tuple[tuple[str, int], ...]
    state_counts: tuple[tuple[str, int], ...]
    improved_count: int
    regressed_or_counterexample_count: int
    independently_reproduced_count: int
    proof_validity: str
    theorem_resolution: str
    claim_state_mutated: bool
    portfolio_sha256: str


def create_experiment_plan(transfer: KnowledgeTransfer,
                           plan: TransferExperimentPlan) -> TransferExperimentRecord:
    plan.validate(transfer)
    return _make_record(plan, "PLANNED", None)


def _make_record(plan: TransferExperimentPlan, state: str,
                 result: TransferExperimentResult | None) -> TransferExperimentRecord:
    fields = dict(plan=plan, state=state, result=result)
    return TransferExperimentRecord(**fields, record_sha256=_digest(fields))


def validate_experiment_record(record: TransferExperimentRecord,
                               transfer: KnowledgeTransfer) -> bool:
    if not isinstance(record, TransferExperimentRecord):
        raise ValueError("TransferExperimentRecord required")
    record.plan.validate(transfer)
    if record.state not in EXPERIMENT_STATES:
        raise ValueError("unsupported experiment state")
    if record.state in {"COMPLETED", "INDEPENDENTLY_REPRODUCED", "CLOSED", "INCONCLUSIVE"} and record.result is None:
        raise ValueError("completed experiment state requires a result")
    if record.result is not None:
        record.result.validate()
        if record.result.experiment_id != record.plan.experiment_id:
            raise ValueError("result experiment_id mismatch")
    if record.state == "INDEPENDENTLY_REPRODUCED" and not (
            record.result and record.result.independent_reproduction_ref.strip()):
        raise ValueError("independent reproduction requires its own evidence reference")
    fields = {k: v for k, v in asdict(record).items() if k != "record_sha256"}
    if _digest(fields) != record.record_sha256:
        raise ValueError("experiment record digest mismatch")
    return True


def start_experiment(record: TransferExperimentRecord) -> TransferExperimentRecord:
    if record.state != "PLANNED":
        raise ValueError("only planned experiments can start")
    if record.result is not None:
        raise ValueError("planned experiment cannot already have a result")
    return _make_record(record.plan, "RUNNING", None)


def record_experiment_result(record: TransferExperimentRecord,
                             result: TransferExperimentResult) -> TransferExperimentRecord:
    if record.state != "RUNNING":
        raise ValueError("results can only be recorded for running experiments")
    result.validate()
    if result.experiment_id != record.plan.experiment_id:
        raise ValueError("result experiment_id mismatch")
    state = "INCONCLUSIVE" if result.outcome == "INCONCLUSIVE" else "COMPLETED"
    return _make_record(record.plan, state, result)


def record_independent_reproduction(record: TransferExperimentRecord,
                                    reproduction_ref: str) -> TransferExperimentRecord:
    _nonempty(reproduction_ref, "reproduction_ref")
    if record.state != "COMPLETED" or record.result is None:
        raise ValueError("independent reproduction requires a completed experiment")
    if record.result.outcome == "INCONCLUSIVE":
        raise ValueError("inconclusive result cannot be independently reproduced as a finding")
    updated = replace(record.result, independent_reproduction_ref=reproduction_ref)
    return _make_record(record.plan, "INDEPENDENTLY_REPRODUCED", updated)


def close_experiment(record: TransferExperimentRecord,
                     adjudication_ref: str) -> TransferExperimentRecord:
    _nonempty(adjudication_ref, "adjudication_ref")
    if record.state not in {"COMPLETED", "INDEPENDENTLY_REPRODUCED", "INCONCLUSIVE"}:
        raise ValueError("only completed or inconclusive experiments can be closed")
    if record.state == "COMPLETED" and record.result and record.result.outcome == "IMPROVED" and not (
            record.result.independent_reproduction_ref.strip()):
        raise ValueError("an improvement cannot be closed without independent reproduction")
    # Adjudication is retained as a limitation/audit note, not a proof-state transition.
    result = replace(record.result, limitations=record.result.limitations +
                     (f"ADJUDICATION:{adjudication_ref}",)) if record.result else None
    return _make_record(record.plan, "CLOSED", result)


def build_validation_portfolio(records: Iterable[TransferExperimentRecord],
                               transfers: Iterable[KnowledgeTransfer]) -> TransferValidationPortfolio:
    transfer_rows = tuple(transfers)
    by_id = {row.transfer_id: row for row in transfer_rows}
    if len(by_id) != len(transfer_rows):
        raise ValueError("duplicate transfer IDs")
    rows = tuple(records)
    seen = set()
    for record in rows:
        if record.plan.experiment_id in seen:
            raise ValueError("duplicate experiment_id")
        seen.add(record.plan.experiment_id)
        transfer = by_id.get(record.plan.transfer_id)
        if transfer is None:
            raise ValueError("experiment references unknown transfer")
        validate_experiment_record(record, transfer)
    outcome_counts = tuple((outcome, sum(
        row.result is not None and row.result.outcome == outcome for row in rows))
        for outcome in sorted(OUTCOMES))
    state_counts = tuple((state, sum(row.state == state for row in rows))
                         for state in sorted(EXPERIMENT_STATES))
    fields = dict(
        records=rows,
        outcome_counts=outcome_counts,
        state_counts=state_counts,
        improved_count=sum(row.result is not None and row.result.outcome == "IMPROVED" for row in rows),
        regressed_or_counterexample_count=sum(row.result is not None and row.result.outcome in {
            "REGRESSED", "COUNTEREXAMPLE_FOUND"} for row in rows),
        independently_reproduced_count=sum(row.state == "INDEPENDENTLY_REPRODUCED" or (
            row.result is not None and bool(row.result.independent_reproduction_ref)) for row in rows),
        proof_validity="NOT_VERIFIED",
        theorem_resolution="NOT_ASSESSED",
        claim_state_mutated=False,
    )
    return TransferValidationPortfolio(**fields, portfolio_sha256=_digest(fields))


def validate_validation_portfolio(portfolio: TransferValidationPortfolio,
                                  transfers: Iterable[KnowledgeTransfer]) -> bool:
    if not isinstance(portfolio, TransferValidationPortfolio):
        raise ValueError("TransferValidationPortfolio required")
    by_id = {row.transfer_id: row for row in transfers}
    for record in portfolio.records:
        transfer = by_id.get(record.plan.transfer_id)
        if transfer is None:
            raise ValueError("portfolio references unknown transfer")
        validate_experiment_record(record, transfer)
    fields = {k: v for k, v in asdict(portfolio).items() if k != "portfolio_sha256"}
    if _digest(fields) != portfolio.portfolio_sha256:
        raise ValueError("validation portfolio digest mismatch")
    if (portfolio.proof_validity, portfolio.theorem_resolution,
            portfolio.claim_state_mutated) != ("NOT_VERIFIED", "NOT_ASSESSED", False):
        raise ValueError("experiment outcomes cannot promote proof or theorem state")
    return True
