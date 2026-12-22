"""Milestone 229: independently reproduced learning and human-approved resource allocation."""
from __future__ import annotations
from dataclasses import asdict, dataclass
import hashlib
import json
import math
from typing import Iterable

from imia.research_strategy_synthesis_227 import (
    ResearchStrategyPortfolio, validate_research_strategy_portfolio,
)
from imia.adaptive_strategy_feedback_228 import (
    AdaptiveStrategyFeedbackPortfolio, validate_adaptive_strategy_feedback,
)

PROBLEMS = ("riemann_hypothesis", "p_vs_np", "navier_stokes",
            "yang_mills", "birch_swinnerton_dyer", "hodge_conjecture")
REPRODUCIBLE_OUTCOMES = frozenset({
    "IMPROVED", "NO_IMPROVEMENT", "REGRESSED", "COUNTEREXAMPLE_FOUND",
})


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


def _nonnegative(value, name):
    if (not isinstance(value, (int, float)) or isinstance(value, bool)
            or not math.isfinite(value) or value < 0):
        raise ValueError(f"{name} must be a non-negative number")


@dataclass(frozen=True)
class IndependentLearningAttestation:
    candidate_id: str
    experiment_id: str
    outcome: str
    evidence_ref: str
    independent_reproduction_ref: str
    independent_reviewer_ref: str
    independence_attestation_ref: str
    source_observation_ids: tuple[str, ...]
    counterexample_refs: tuple[str, ...]

    def validate(self):
        for name in ("candidate_id", "experiment_id", "outcome", "evidence_ref",
                     "independent_reproduction_ref", "independent_reviewer_ref",
                     "independence_attestation_ref"):
            _required(getattr(self, name), name)
        if self.outcome not in REPRODUCIBLE_OUTCOMES:
            raise ValueError("outcome is not eligible for reproduced learning")
        if (not isinstance(self.source_observation_ids, tuple)
                or not self.source_observation_ids
                or any(not isinstance(x, str) or not x.strip()
                       for x in self.source_observation_ids)):
            raise ValueError("source_observation_ids must contain observation IDs")
        if len(set(self.source_observation_ids)) != len(self.source_observation_ids):
            raise ValueError("duplicate source observation ID")
        if not isinstance(self.counterexample_refs, tuple) or any(
                not isinstance(x, str) or not x.strip() for x in self.counterexample_refs):
            raise ValueError("counterexample_refs must be non-empty strings")
        if self.outcome == "COUNTEREXAMPLE_FOUND" and not self.counterexample_refs:
            raise ValueError("reproduced counterexample requires counterexample references")
        return self


@dataclass(frozen=True)
class CandidateAllocation:
    candidate_id: str
    problem_id: str
    base_priority: float
    reproduced_priority_adjustment: float
    adjusted_priority: float
    estimated_cost: float
    estimated_duration_days: int
    allocation_status: str
    blockers: tuple[str, ...]
    rationale: str


@dataclass(frozen=True)
class ResearchResourceAllocationPortfolio:
    source_strategy_sha256: str
    source_feedback_sha256: str
    attestations_sha256: str
    allocations: tuple[CandidateAllocation, ...]
    proposed_candidate_ids: tuple[str, ...]
    approved_candidate_ids: tuple[str, ...]
    deferred_candidate_ids: tuple[str, ...]
    blocked_candidate_ids: tuple[str, ...]
    campaign_cost_totals: tuple[tuple[str, float], ...]
    campaign_duration_totals: tuple[tuple[str, int], ...]
    total_proposed_cost: float
    total_proposed_duration_days: int
    budget_limit: float
    duration_limit_days: int
    allocation_approval_recorded: bool
    applied_resource_allocation: bool
    requires_human_review: bool
    proof_validity: str
    theorem_resolution: str
    claim_state_mutated: bool
    portfolio_sha256: str


def build_research_resource_allocation(
    strategy: ResearchStrategyPortfolio,
    feedback: AdaptiveStrategyFeedbackPortfolio,
    attestations: Iterable[IndependentLearningAttestation],
    *,
    budget_limit: float,
    duration_limit_days: int,
    campaign_budget_limits: tuple[tuple[str, float], ...] = (),
    campaign_duration_limits: tuple[tuple[str, int], ...] = (),
    max_candidates: int = 12,
    allocation_approval: bool = False,
) -> ResearchResourceAllocationPortfolio:
    validate_research_strategy_portfolio(strategy)
    validate_adaptive_strategy_feedback(feedback)
    _nonnegative(budget_limit, "budget_limit")
    if not isinstance(duration_limit_days, int) or isinstance(duration_limit_days, bool) or duration_limit_days < 1:
        raise ValueError("duration_limit_days must be a positive integer")
    if not isinstance(max_candidates, int) or isinstance(max_candidates, bool) or not 1 <= max_candidates <= 100:
        raise ValueError("max_candidates must be between 1 and 100")
    if not isinstance(allocation_approval, bool):
        raise ValueError("allocation_approval must be boolean")
    if feedback.source_strategy_sha256 != strategy.portfolio_sha256:
        raise ValueError("feedback is not bound to the supplied strategy portfolio")
    if feedback.applied_priority_deltas and not feedback.human_approval_recorded:
        raise ValueError("feedback priority adjustments lack human approval")

    def limits(rows, name, numeric_type):
        result = {}
        for problem, value in rows:
            if problem not in PROBLEMS or problem in result:
                raise ValueError(f"{name} contains invalid or duplicate campaign")
            if numeric_type is int:
                if not isinstance(value, int) or isinstance(value, bool) or value < 0:
                    raise ValueError(f"{name} values must be non-negative integers")
            else:
                _nonnegative(value, f"{name} value")
            result[problem] = value
        return result

    campaign_budgets = limits(campaign_budget_limits, "campaign_budget_limits", float)
    campaign_days = limits(campaign_duration_limits, "campaign_duration_limits", int)
    rows = tuple(attestations)
    if len({a.candidate_id for a in rows}) != len(rows):
        raise ValueError("duplicate candidate attestation")
    for attestation in rows:
        attestation.validate()
        source_feedback = next((x for x in feedback.feedback
                                if x.candidate_id == attestation.candidate_id), None)
        if source_feedback is None or not set(attestation.source_observation_ids).issubset(
                set(source_feedback.observation_ids)):
            raise ValueError("attestation must bind to source feedback observation IDs")
    by_candidate = {a.candidate_id: a for a in rows}
    assessment_by_id = {a.candidate_id: a for a in strategy.assessments}
    if any(candidate_id not in assessment_by_id for candidate_id in by_candidate):
        raise ValueError("attestation references unknown strategy candidate")

    feedback_by_id = {x.candidate_id: x for x in feedback.feedback}
    adjustments = {}
    for candidate_id, item in feedback_by_id.items():
        delta = item.applied_priority_delta if feedback.human_approval_recorded else 0.0
        attestation = by_candidate.get(candidate_id)
        if delta > 0:
            if not attestation or attestation.outcome != "IMPROVED":
                delta = 0.0
        elif delta < 0:
            if not attestation or attestation.outcome not in {
                    "NO_IMPROVEMENT", "REGRESSED", "COUNTEREXAMPLE_FOUND"}:
                delta = 0.0
        adjustments[candidate_id] = delta

    ranked = []
    for candidate_id, assessment in assessment_by_id.items():
        blockers = []
        if candidate_id not in strategy.selected_candidate_ids:
            blockers.append("NOT_SELECTED_IN_SOURCE_STRATEGY")
        if not assessment.eligible or assessment.selection_status != "SELECTED_FOR_HUMAN_REVIEW":
            blockers.append("SOURCE_STRATEGY_ASSESSMENT_NOT_ELIGIBLE")
        attestation = by_candidate.get(candidate_id)
        delta = adjustments.get(candidate_id, 0.0)
        if delta != 0 and attestation is None:
            blockers.append("INDEPENDENT_REPRODUCTION_REQUIRED_FOR_ADJUSTMENT")
        if assessment.problem_id not in PROBLEMS:
            blockers.append("UNKNOWN_CAMPAIGN")
        ranked.append((assessment, delta, tuple(blockers)))
    ranked.sort(key=lambda row: (
        bool(row[2]),
        -((row[0].priority_score + row[1]) / max(row[0].estimated_cost, 1.0)),
        -(row[0].priority_score + row[1]),
        row[0].candidate_id,
    ))

    proposed = []
    allocations = []
    used_cost = 0.0
    used_days = 0
    cost_by_campaign = {p: 0.0 for p in PROBLEMS}
    days_by_campaign = {p: 0 for p in PROBLEMS}
    for assessment, delta, blockers in ranked:
        candidate_id = assessment.candidate_id
        if blockers:
            status, rationale = "BLOCKED", "Candidate failed source-strategy or campaign eligibility gates."
        elif len(proposed) >= max_candidates:
            status, rationale = "DEFERRED_CAPACITY", "Portfolio candidate capacity reached."
        elif used_cost + assessment.estimated_cost > budget_limit:
            status, rationale = "DEFERRED_BUDGET", "Candidate exceeds remaining portfolio budget."
        elif used_days + assessment.estimated_duration_days > duration_limit_days:
            status, rationale = "DEFERRED_DURATION", "Candidate exceeds remaining portfolio duration."
        elif assessment.problem_id in campaign_budgets and (
                cost_by_campaign[assessment.problem_id] + assessment.estimated_cost
                > campaign_budgets[assessment.problem_id]):
            status, rationale = "DEFERRED_CAMPAIGN_BUDGET", "Campaign-specific budget cap reached."
        elif assessment.problem_id in campaign_days and (
                days_by_campaign[assessment.problem_id] + assessment.estimated_duration_days
                > campaign_days[assessment.problem_id]):
            status, rationale = "DEFERRED_CAMPAIGN_DURATION", "Campaign-specific duration cap reached."
        else:
            status, rationale = "PROPOSED_FOR_HUMAN_APPROVAL", "Fits global and campaign resource constraints."
            proposed.append(candidate_id)
            used_cost += assessment.estimated_cost
            used_days += assessment.estimated_duration_days
            cost_by_campaign[assessment.problem_id] += assessment.estimated_cost
            days_by_campaign[assessment.problem_id] += assessment.estimated_duration_days
        allocations.append(CandidateAllocation(
            candidate_id, assessment.problem_id, assessment.priority_score, delta,
            round(assessment.priority_score + delta, 2), assessment.estimated_cost,
            assessment.estimated_duration_days, status, blockers, rationale))

    approved = tuple(proposed) if allocation_approval else ()
    fields = dict(
        source_strategy_sha256=strategy.portfolio_sha256,
        source_feedback_sha256=feedback.portfolio_sha256,
        attestations_sha256=_digest(rows),
        allocations=tuple(allocations),
        proposed_candidate_ids=tuple(proposed),
        approved_candidate_ids=approved,
        deferred_candidate_ids=tuple(x.candidate_id for x in allocations if x.allocation_status.startswith("DEFERRED")),
        blocked_candidate_ids=tuple(x.candidate_id for x in allocations if x.allocation_status == "BLOCKED"),
        campaign_cost_totals=tuple((p, round(cost_by_campaign[p], 2)) for p in PROBLEMS),
        campaign_duration_totals=tuple((p, days_by_campaign[p]) for p in PROBLEMS),
        total_proposed_cost=round(used_cost, 2),
        total_proposed_duration_days=used_days,
        budget_limit=budget_limit,
        duration_limit_days=duration_limit_days,
        allocation_approval_recorded=allocation_approval,
        applied_resource_allocation=False,
        requires_human_review=bool(proposed) and not allocation_approval,
        proof_validity="NOT_VERIFIED",
        theorem_resolution="NOT_ASSESSED",
        claim_state_mutated=False,
    )
    return ResearchResourceAllocationPortfolio(**fields, portfolio_sha256=_digest(fields))


def validate_research_resource_allocation(
    portfolio: ResearchResourceAllocationPortfolio,
) -> bool:
    if not isinstance(portfolio, ResearchResourceAllocationPortfolio):
        raise ValueError("ResearchResourceAllocationPortfolio required")
    if (portfolio.proof_validity, portfolio.theorem_resolution,
            portfolio.claim_state_mutated) != ("NOT_VERIFIED", "NOT_ASSESSED", False):
        raise ValueError("resource allocation cannot promote proof or theorem state")
    if portfolio.applied_resource_allocation:
        raise ValueError("this engine only produces allocation proposals; it cannot execute resources")
    if not portfolio.allocation_approval_recorded and portfolio.approved_candidate_ids:
        raise ValueError("approved candidates require explicit allocation approval")
    if portfolio.total_proposed_cost > portfolio.budget_limit:
        raise ValueError("proposed cost exceeds budget")
    if portfolio.total_proposed_duration_days > portfolio.duration_limit_days:
        raise ValueError("proposed duration exceeds limit")
    if set(portfolio.approved_candidate_ids) - set(portfolio.proposed_candidate_ids):
        raise ValueError("approved candidates must be in proposed set")
    payload = {k: v for k, v in asdict(portfolio).items() if k != "portfolio_sha256"}
    if _digest(payload) != portfolio.portfolio_sha256:
        raise ValueError("resource allocation digest mismatch")
    return True
