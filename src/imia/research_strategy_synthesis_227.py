"""Milestone 227: cross-problem research strategy synthesis and portfolio optimization.

Produces an auditable, budget-bounded advisory portfolio. It does not execute
experiments, establish evidence authenticity, or infer mathematical proof.
"""
from __future__ import annotations
from dataclasses import asdict, dataclass
import hashlib
import json
from typing import Iterable

from imia.six_campaign_discovery_benchmark_223 import (
    SixCampaignDiscoveryBenchmark, validate_six_campaign_benchmark,
)
from imia.iterative_hypothesis_rechallenge_226 import (
    RechallengeConvergencePortfolio, validate_rechallenge_convergence_portfolio,
)

PROBLEMS = ("riemann_hypothesis", "p_vs_np", "navier_stokes",
            "yang_mills", "birch_swinnerton_dyer", "hodge_conjecture")


def _jsonable(v):
    if hasattr(v, "__dataclass_fields__"):
        return _jsonable(asdict(v))
    if isinstance(v, (tuple, list)):
        return [_jsonable(x) for x in v]
    if isinstance(v, dict):
        return {str(k): _jsonable(x) for k, x in v.items()}
    return v


def _digest(v):
    return hashlib.sha256(json.dumps(_jsonable(v), sort_keys=True,
        separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode()).hexdigest()


def _number(v, name, low, high):
    if not isinstance(v, (int, float)) or isinstance(v, bool) or not low <= v <= high:
        raise ValueError(f"{name} must be between {low} and {high}")


def _strings(v, name):
    if not isinstance(v, tuple) or any(not isinstance(x, str) or not x.strip() for x in v):
        raise ValueError(f"{name} must be a tuple of non-empty strings")


@dataclass(frozen=True)
class ExperimentStrategyCandidate:
    candidate_id: str
    hypothesis_id: str
    problem_id: str
    research_question: str
    protocol_ref: str
    evidence_gap_refs: tuple[str, ...]
    prerequisite_refs: tuple[str, ...]
    estimated_cost: float
    estimated_duration_days: int
    expected_information_gain: float
    feasibility: float
    risk: float
    cross_problem_reuse: float
    human_priority: float

    def validate(self):
        for name in ("candidate_id", "hypothesis_id", "problem_id",
                     "research_question", "protocol_ref"):
            if not isinstance(getattr(self, name), str) or not getattr(self, name).strip():
                raise ValueError(f"{name} must be non-empty")
        if self.problem_id not in PROBLEMS:
            raise ValueError("unsupported Millennium Problem campaign")
        _strings(self.evidence_gap_refs, "evidence_gap_refs")
        _strings(self.prerequisite_refs, "prerequisite_refs")
        _number(self.estimated_cost, "estimated_cost", 0, 1e12)
        if not isinstance(self.estimated_duration_days, int) or isinstance(self.estimated_duration_days, bool) or self.estimated_duration_days < 1:
            raise ValueError("estimated_duration_days must be a positive integer")
        for name in ("expected_information_gain", "feasibility", "risk",
                     "cross_problem_reuse", "human_priority"):
            _number(getattr(self, name), name, 0, 100)
        return self


@dataclass(frozen=True)
class StrategyAssessment:
    candidate_id: str
    hypothesis_id: str
    problem_id: str
    priority_score: float
    eligible: bool
    selection_status: str
    estimated_cost: float
    estimated_duration_days: int
    score_components: tuple[tuple[str, float], ...]
    blockers: tuple[str, ...]
    rationale: str


@dataclass(frozen=True)
class ResearchStrategyPortfolio:
    source_benchmark_sha256: str
    source_convergence_sha256: str
    assessments: tuple[StrategyAssessment, ...]
    selected_candidate_ids: tuple[str, ...]
    deferred_candidate_ids: tuple[str, ...]
    blocked_candidate_ids: tuple[str, ...]
    campaign_coverage: tuple[tuple[str, int], ...]
    total_selected_cost: float
    total_selected_duration_days: int
    budget_limit: float
    duration_limit_days: int
    objective: str
    proof_validity: str
    theorem_resolution: str
    claim_state_mutated: bool
    portfolio_sha256: str


def build_research_strategy_portfolio(
    benchmark: SixCampaignDiscoveryBenchmark,
    convergence: RechallengeConvergencePortfolio,
    candidates: Iterable[ExperimentStrategyCandidate],
    *,
    budget_limit: float,
    duration_limit_days: int,
    max_candidates: int = 12,
) -> ResearchStrategyPortfolio:
    validate_six_campaign_benchmark(benchmark)
    validate_rechallenge_convergence_portfolio(convergence)
    _number(budget_limit, "budget_limit", 0, 1e12)
    if not isinstance(duration_limit_days, int) or isinstance(duration_limit_days, bool) or duration_limit_days < 1:
        raise ValueError("duration_limit_days must be a positive integer")
    if not isinstance(max_candidates, int) or isinstance(max_candidates, bool) or not 1 <= max_candidates <= 100:
        raise ValueError("max_candidates must be between 1 and 100")
    rows = tuple(candidates)
    if len({c.candidate_id for c in rows}) != len(rows):
        raise ValueError("duplicate candidate_id")
    stabilized = set(convergence.stabilized_for_review_ids)
    campaign_ids = {m.problem_id for m in benchmark.campaign_metrics}
    scored = []
    for c in rows:
        c.validate()
        blockers = []
        if c.problem_id not in campaign_ids:
            blockers.append("CAMPAIGN_NOT_IN_BENCHMARK")
        if c.hypothesis_id not in stabilized:
            blockers.append("HYPOTHESIS_NOT_STABILIZED_FOR_REVIEW")
        if not c.evidence_gap_refs:
            blockers.append("NO_EXPLICIT_EVIDENCE_GAP")
        score = round(
            0.30*c.expected_information_gain + 0.20*c.feasibility
            + 0.15*(100-c.risk) + 0.15*c.cross_problem_reuse
            + 0.20*c.human_priority, 2)
        components = (("information_gain", c.expected_information_gain),
                      ("feasibility", c.feasibility), ("risk_adjusted", 100-c.risk),
                      ("cross_problem_reuse", c.cross_problem_reuse),
                      ("human_priority", c.human_priority))
        scored.append((c, score, tuple(blockers), components))
    # Deterministic greedy selection: score density, then score, then stable ID.
    ranked = sorted(scored, key=lambda x: (
        -(x[1] / max(x[0].estimated_cost, 1.0)), -x[1], x[0].candidate_id))
    selected, assessments = [], []
    used_cost, used_days = 0.0, 0
    selected_ids = set()
    for c, score, blockers, components in ranked:
        if blockers:
            status, rationale = "BLOCKED", "Required campaign, hypothesis, or evidence-gap gate is not met."
        elif any(p not in selected_ids for p in c.prerequisite_refs):
            status, rationale = "DEFERRED_PREREQUISITE", "One or more prerequisite candidate IDs are not selected."
        elif len(selected) >= max_candidates:
            status, rationale = "DEFERRED_CAPACITY", "Candidate-count capacity reached."
        elif used_cost + c.estimated_cost > budget_limit:
            status, rationale = "DEFERRED_BUDGET", "Estimated cost exceeds remaining portfolio budget."
        elif used_days + c.estimated_duration_days > duration_limit_days:
            status, rationale = "DEFERRED_DURATION", "Estimated duration exceeds remaining portfolio time."
        else:
            status, rationale = "SELECTED_FOR_HUMAN_REVIEW", "Highest-ranked feasible candidate fitting current portfolio constraints."
            selected.append(c)
            selected_ids.add(c.candidate_id)
            used_cost += c.estimated_cost
            used_days += c.estimated_duration_days
        assessments.append(StrategyAssessment(c.candidate_id, c.hypothesis_id, c.problem_id,
            score, not blockers, status, c.estimated_cost, c.estimated_duration_days,
            components, blockers, rationale))
    coverage = tuple((p, sum(c.problem_id == p for c in selected)) for p in PROBLEMS)
    fields = dict(
        source_benchmark_sha256=benchmark.benchmark_sha256,
        source_convergence_sha256=convergence.portfolio_sha256,
        assessments=tuple(assessments),
        selected_candidate_ids=tuple(c.candidate_id for c in selected),
        deferred_candidate_ids=tuple(a.candidate_id for a in assessments if a.selection_status.startswith("DEFERRED")),
        blocked_candidate_ids=tuple(a.candidate_id for a in assessments if a.selection_status == "BLOCKED"),
        campaign_coverage=coverage,
        total_selected_cost=round(used_cost, 2),
        total_selected_duration_days=used_days,
        budget_limit=budget_limit,
        duration_limit_days=duration_limit_days,
        objective="Deterministic greedy advisory ranking by information gain, feasibility, risk, cross-problem reuse, and human priority under budget/time/capacity constraints.",
        proof_validity="NOT_VERIFIED", theorem_resolution="NOT_ASSESSED", claim_state_mutated=False,
    )
    return ResearchStrategyPortfolio(**fields, portfolio_sha256=_digest(fields))


def validate_research_strategy_portfolio(portfolio: ResearchStrategyPortfolio) -> bool:
    if not isinstance(portfolio, ResearchStrategyPortfolio):
        raise ValueError("ResearchStrategyPortfolio required")
    if (portfolio.proof_validity, portfolio.theorem_resolution, portfolio.claim_state_mutated) != ("NOT_VERIFIED", "NOT_ASSESSED", False):
        raise ValueError("strategy portfolio cannot promote theorem or proof state")
    if len(portfolio.selected_candidate_ids) != len(set(portfolio.selected_candidate_ids)):
        raise ValueError("duplicate selected candidate")
    if portfolio.total_selected_cost > portfolio.budget_limit:
        raise ValueError("selected cost exceeds budget")
    if portfolio.total_selected_duration_days > portfolio.duration_limit_days:
        raise ValueError("selected duration exceeds limit")
    payload = {k:v for k,v in asdict(portfolio).items() if k != "portfolio_sha256"}
    if _digest(payload) != portfolio.portfolio_sha256:
        raise ValueError("strategy portfolio digest mismatch")
    return True
