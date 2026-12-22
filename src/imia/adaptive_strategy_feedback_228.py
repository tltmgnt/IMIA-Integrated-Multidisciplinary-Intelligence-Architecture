"""Milestone 228: evidence-gated adaptive strategy feedback and reallocation."""
from __future__ import annotations
from dataclasses import asdict, dataclass
import hashlib
import json
from typing import Iterable

from imia.research_strategy_synthesis_227 import (
    ResearchStrategyPortfolio, validate_research_strategy_portfolio,
)

EVIDENCE_STATES = frozenset({"VERIFIED", "UNVERIFIED", "REJECTED", "MISSING"})
OUTCOMES = frozenset({"IMPROVED", "NO_IMPROVEMENT", "REGRESSED",
                      "COUNTEREXAMPLE_FOUND", "INCONCLUSIVE"})
MAX_PRIORITY_DELTA = 10.0


def _jsonable(value):
    if hasattr(value, "__dataclass_fields__"):
        return _jsonable(asdict(value))
    if isinstance(value, (tuple, list)):
        return [_jsonable(x) for x in value]
    if isinstance(value, dict):
        return {str(k): _jsonable(v) for k, v in value.items()}
    return value


def _digest(value):
    raw = json.dumps(_jsonable(value), sort_keys=True, separators=(",", ":"),
                     ensure_ascii=False, allow_nan=False).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def _required(value, name):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{name} must be a non-empty string")


@dataclass(frozen=True)
class StrategyObservation:
    observation_id: str
    candidate_id: str
    outcome: str
    evidence_state: str
    expected_information_gain: float
    actual_information_gain: float | None
    actual_cost: float | None
    actual_duration_days: int | None
    evidence_refs: tuple[str, ...]
    counterexample_refs: tuple[str, ...]
    reproduction_ref: str
    researcher_feedback: str
    recorded_at: str

    def validate(self):
        for name in ("observation_id", "candidate_id", "outcome",
                     "evidence_state", "reproduction_ref", "researcher_feedback",
                     "recorded_at"):
            _required(getattr(self, name), name)
        if self.outcome not in OUTCOMES:
            raise ValueError("unsupported outcome")
        if self.evidence_state not in EVIDENCE_STATES:
            raise ValueError("unsupported evidence state")
        for name in ("expected_information_gain", "actual_information_gain", "actual_cost"):
            value = getattr(self, name)
            if value is not None and (not isinstance(value, (int, float))
                                      or isinstance(value, bool) or value < 0):
                raise ValueError(f"{name} must be a non-negative number or None")
        if self.actual_duration_days is not None and (
            not isinstance(self.actual_duration_days, int)
            or isinstance(self.actual_duration_days, bool)
            or self.actual_duration_days < 0
        ):
            raise ValueError("actual_duration_days must be a non-negative integer or None")
        for name in ("evidence_refs", "counterexample_refs"):
            refs = getattr(self, name)
            if not isinstance(refs, tuple) or any(not isinstance(x, str) or not x.strip() for x in refs):
                raise ValueError(f"{name} must be a tuple of non-empty strings")
        if self.evidence_state == "VERIFIED" and not self.evidence_refs:
            raise ValueError("verified observation requires evidence references")
        if self.outcome == "COUNTEREXAMPLE_FOUND" and not self.counterexample_refs:
            raise ValueError("counterexample outcome requires counterexample references")
        if self.evidence_state != "VERIFIED" and self.reproduction_ref:
            # A reference may be recorded, but cannot confer verified status.
            pass
        return self


@dataclass(frozen=True)
class CandidateFeedback:
    candidate_id: str
    observation_ids: tuple[str, ...]
    verified_observation_count: int
    unverified_observation_count: int
    rejected_observation_count: int
    missing_observation_count: int
    verified_information_yield: float | None
    proposed_priority_delta: float
    applied_priority_delta: float
    feedback_status: str
    rationale: str


@dataclass(frozen=True)
class AdaptiveStrategyFeedbackPortfolio:
    source_strategy_sha256: str
    observations_sha256: str
    feedback: tuple[CandidateFeedback, ...]
    proposed_reallocation_order: tuple[str, ...]
    human_approval_recorded: bool
    applied_priority_deltas: tuple[tuple[str, float], ...]
    verified_observation_count: int
    unverified_observation_count: int
    rejected_observation_count: int
    missing_observation_count: int
    requires_human_review: bool
    proof_validity: str
    theorem_resolution: str
    claim_state_mutated: bool
    portfolio_sha256: str


def build_adaptive_strategy_feedback(
    strategy: ResearchStrategyPortfolio,
    observations: Iterable[StrategyObservation],
    *,
    human_approval: bool = False,
    max_priority_delta: float = MAX_PRIORITY_DELTA,
) -> AdaptiveStrategyFeedbackPortfolio:
    validate_research_strategy_portfolio(strategy)
    if not isinstance(human_approval, bool):
        raise ValueError("human_approval must be boolean")
    if (not isinstance(max_priority_delta, (int, float)) or isinstance(max_priority_delta, bool)
            or not 0 <= max_priority_delta <= MAX_PRIORITY_DELTA):
        raise ValueError("max_priority_delta must be between 0 and 10")
    rows = tuple(observations)
    if len({o.observation_id for o in rows}) != len(rows):
        raise ValueError("duplicate observation_id")
    known = {a.candidate_id for a in strategy.assessments}
    if any(o.candidate_id not in known for o in rows):
        raise ValueError("observation references unknown strategy candidate")
    grouped = {cid: [] for cid in known}
    for row in rows:
        row.validate()
        grouped[row.candidate_id].append(row)

    feedback = []
    verified_total = unverified_total = rejected_total = missing_total = 0
    for assessment in strategy.assessments:
        items = grouped[assessment.candidate_id]
        verified = [o for o in items if o.evidence_state == "VERIFIED"]
        unverified = [o for o in items if o.evidence_state == "UNVERIFIED"]
        rejected = [o for o in items if o.evidence_state == "REJECTED"]
        missing = [o for o in items if o.evidence_state == "MISSING"]
        verified_total += len(verified)
        unverified_total += len(unverified)
        rejected_total += len(rejected)
        missing_total += len(missing)
        yield_values = [o.actual_information_gain / max(o.expected_information_gain, 1.0)
                        for o in verified if o.actual_information_gain is not None]
        ratio = sum(yield_values) / len(yield_values) if yield_values else None
        delta = 0.0
        status = "NO_VERIFIED_OBSERVATION"
        rationale = "No verified outcome; unverified reports do not change priority."
        if verified:
            outcomes = {o.outcome for o in verified}
            if "COUNTEREXAMPLE_FOUND" in outcomes or "REGRESSED" in outcomes:
                delta, status = -max_priority_delta, "ADVERSE_VERIFIED_FINDING"
                rationale = "Verified adverse finding proposes a bounded priority reduction."
            elif ratio is not None and ratio >= 1.0 and "IMPROVED" in outcomes:
                delta, status = max_priority_delta, "VERIFIED_HIGH_YIELD"
                rationale = "Verified information yield met or exceeded expectation."
            elif "NO_IMPROVEMENT" in outcomes or (ratio is not None and ratio < 0.5):
                delta, status = -max_priority_delta / 2, "VERIFIED_LOW_YIELD"
                rationale = "Verified low-yield result proposes a bounded reduction."
            else:
                status = "VERIFIED_MIXED_OR_INCONCLUSIVE"
                rationale = "Verified result recorded; no directional adjustment justified."
        applied = delta if human_approval else 0.0
        feedback.append(CandidateFeedback(
            assessment.candidate_id, tuple(o.observation_id for o in items),
            len(verified), len(unverified), len(rejected), len(missing),
            round(ratio, 4) if ratio is not None else None,
            round(delta, 2), round(applied, 2), status, rationale))
    order = tuple(x.candidate_id for x in sorted(
        feedback, key=lambda x: (-(next(a.priority_score for a in strategy.assessments
                                         if a.candidate_id == x.candidate_id) + x.proposed_priority_delta),
                                 x.candidate_id)))
    fields = dict(
        source_strategy_sha256=strategy.portfolio_sha256,
        observations_sha256=_digest(rows),
        feedback=tuple(feedback),
        proposed_reallocation_order=order,
        human_approval_recorded=human_approval,
        applied_priority_deltas=tuple((x.candidate_id, x.applied_priority_delta)
                                      for x in feedback if x.applied_priority_delta),
        verified_observation_count=verified_total,
        unverified_observation_count=unverified_total,
        rejected_observation_count=rejected_total,
        missing_observation_count=missing_total,
        requires_human_review=bool(rows) and not human_approval,
        proof_validity="NOT_VERIFIED", theorem_resolution="NOT_ASSESSED",
        claim_state_mutated=False,
    )
    return AdaptiveStrategyFeedbackPortfolio(**fields, portfolio_sha256=_digest(fields))


def validate_adaptive_strategy_feedback(portfolio: AdaptiveStrategyFeedbackPortfolio) -> bool:
    if not isinstance(portfolio, AdaptiveStrategyFeedbackPortfolio):
        raise ValueError("AdaptiveStrategyFeedbackPortfolio required")
    if (portfolio.proof_validity, portfolio.theorem_resolution,
            portfolio.claim_state_mutated) != ("NOT_VERIFIED", "NOT_ASSESSED", False):
        raise ValueError("feedback cannot promote theorem or proof state")
    if not portfolio.human_approval_recorded and portfolio.applied_priority_deltas:
        raise ValueError("priority changes require human approval")
    if any(abs(delta) > MAX_PRIORITY_DELTA for _, delta in portfolio.applied_priority_deltas):
        raise ValueError("applied priority delta exceeds bound")
    payload = {k: v for k, v in asdict(portfolio).items() if k != "portfolio_sha256"}
    if _digest(payload) != portfolio.portfolio_sha256:
        raise ValueError("feedback portfolio digest mismatch")
    return True
