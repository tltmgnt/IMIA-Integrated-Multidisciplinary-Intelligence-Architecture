"""Evidence-aware cross-problem research prioritization.

This module ranks proposed research opportunities; it does not estimate which
Millennium Problem is closest to a solution. Inputs are declared planning
judgments normalized to [0, 1], not objective measurements.
"""
from dataclasses import asdict, dataclass
import hashlib
import json
import math
import re
from typing import Iterable

from .millennium_adapters import OPEN, get_problem_adapter, list_problem_adapters

DIMENSIONS = (
    "structural_gap", "expected_research_value", "uncertainty_reduction",
    "dependency_readiness", "evidence_readiness", "execution_feasibility",
)
WEIGHTS = {
    "structural_gap": 0.25,
    "expected_research_value": 0.20,
    "uncertainty_reduction": 0.20,
    "dependency_readiness": 0.15,
    "evidence_readiness": 0.10,
    "execution_feasibility": 0.10,
}
OPEN_PROBLEM_IDS = tuple(x.problem_id for x in list_problem_adapters(include_solved=False))


def _digest(value: object) -> str:
    return hashlib.sha256(json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
        default=str,
    ).encode("utf-8")).hexdigest()


def _required(value: object, name: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(name + " is required")


def _unit(value: object, name: str) -> None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(name + " must be numeric in [0, 1]")
    if not math.isfinite(value) or not 0.0 <= value <= 1.0:
        raise ValueError(name + " must be numeric in [0, 1]")


@dataclass(frozen=True)
class ResearchOpportunity:
    opportunity_id: str
    problem_id: str
    research_track: str
    research_question: str
    structural_gap: float
    expected_research_value: float
    uncertainty_reduction: float
    dependency_readiness: float
    evidence_readiness: float
    execution_feasibility: float
    estimated_resource_units: float
    evidence_basis: str
    evidence_sha256: str

    def validate(self) -> None:
        for field in ("opportunity_id", "research_track", "research_question", "evidence_basis"):
            _required(getattr(self, field), field)
        adapter = get_problem_adapter(self.problem_id)
        if adapter.status != OPEN:
            raise ValueError("prioritization accepts only the six open Millennium Problems")
        for field in DIMENSIONS:
            _unit(getattr(self, field), field)
        cost = self.estimated_resource_units
        if isinstance(cost, bool) or not isinstance(cost, (int, float)) or not math.isfinite(cost) or cost <= 0:
            raise ValueError("estimated_resource_units must be a finite positive number")
        if not isinstance(self.evidence_sha256, str) or not re.fullmatch(r"[0-9a-f]{64}", self.evidence_sha256):
            raise ValueError("evidence_sha256 must be a lowercase SHA-256 digest")


@dataclass(frozen=True)
class OpportunityScore:
    opportunity_id: str
    problem_id: str
    research_track: str
    weighted_merit: float
    resource_efficiency: float
    priority_score: float
    estimated_resource_units: float
    selected_within_budget: bool
    rank: int
    score_sha256: str


@dataclass(frozen=True)
class PrioritizationReport:
    plan_id: str
    resource_budget_units: float
    scores: tuple[OpportunityScore, ...]
    selected_opportunity_ids: tuple[str, ...]
    allocated_resource_units: float
    unallocated_resource_units: float
    open_problem_coverage: tuple[str, ...]
    uncovered_open_problems: tuple[str, ...]
    methodology: str
    limitations: tuple[str, ...]
    report_sha256: str


def _score_payload(opportunity: ResearchOpportunity) -> dict:
    values = {name: getattr(opportunity, name) for name in DIMENSIONS}
    merit = sum(WEIGHTS[name] * values[name] for name in DIMENSIONS)
    efficiency = merit / opportunity.estimated_resource_units
    return {
        "opportunity_id": opportunity.opportunity_id,
        "problem_id": opportunity.problem_id,
        "research_track": opportunity.research_track,
        "weighted_merit": round(merit, 8),
        "resource_efficiency": round(efficiency, 8),
        "priority_score": round(efficiency, 8),
        "estimated_resource_units": float(opportunity.estimated_resource_units),
    }


def prioritize_research(
    plan_id: str,
    opportunities: Iterable[ResearchOpportunity],
    *,
    resource_budget_units: float,
) -> PrioritizationReport:
    _required(plan_id, "plan_id")
    if isinstance(resource_budget_units, bool) or not isinstance(resource_budget_units, (int, float)) or not math.isfinite(resource_budget_units) or resource_budget_units < 0:
        raise ValueError("resource_budget_units must be a finite non-negative number")
    items = tuple(opportunities)
    if not items:
        raise ValueError("at least one research opportunity is required")
    ids = set()
    for item in items:
        if not isinstance(item, ResearchOpportunity):
            raise ValueError("opportunities must contain ResearchOpportunity")
        item.validate()
        if item.opportunity_id in ids:
            raise ValueError("opportunity IDs must be unique")
        ids.add(item.opportunity_id)

    # Greedy, deterministic knapsack heuristic: rank by weighted merit per
    # declared resource unit, then merit, then stable opportunity ID.
    ranked = sorted(
        ((_score_payload(item), item) for item in items),
        key=lambda pair: (
            -pair[0]["priority_score"],
            -pair[0]["weighted_merit"],
            pair[0]["opportunity_id"],
        ),
    )
    remaining = float(resource_budget_units)
    selected = set()
    for payload, item in ranked:
        cost = float(item.estimated_resource_units)
        if cost <= remaining + 1e-12:
            selected.add(item.opportunity_id)
            remaining = max(0.0, remaining - cost)

    scores = []
    for rank, (payload, item) in enumerate(ranked, start=1):
        payload["selected_within_budget"] = item.opportunity_id in selected
        payload["rank"] = rank
        scores.append(OpportunityScore(**{
            **payload, "score_sha256": _digest(payload),
        }))
    selected_ids = tuple(x.opportunity_id for x in scores if x.selected_within_budget)
    covered = tuple(sorted({x.problem_id for x in items if x.opportunity_id in selected}))
    uncovered = tuple(x for x in OPEN_PROBLEM_IDS if x not in covered)
    allocated = float(resource_budget_units) - remaining
    methodology = (
        "Weighted merit = 0.25*structural_gap + 0.20*expected_research_value + "
        "0.20*uncertainty_reduction + 0.15*dependency_readiness + "
        "0.10*evidence_readiness + 0.10*execution_feasibility. "
        "Priority = weighted merit / declared resource units. "
        "Budget selection uses a deterministic greedy heuristic, not an exact optimizer."
    )
    limitations = (
        "Scores are subjective planning inputs and are not objective measurements.",
        "Cross-problem scores are comparable only if teams use consistent definitions, scales, and evidence standards.",
        "A high score does not imply mathematical proximity to a solution or likelihood of proving the Millennium Problem.",
        "Resource units are caller estimates; this module does not measure compute, labor, cost, or calendar time.",
        "Greedy budget allocation can be suboptimal compared with an exact knapsack or portfolio optimizer.",
        "Poincare is excluded because it is solved; its historical adapter is not a live research target.",
        "No theorem status, proof validity, or claim state is changed.",
    )
    payload = {
        "plan_id": plan_id, "resource_budget_units": float(resource_budget_units),
        "scores": [asdict(x) for x in scores],
        "selected_opportunity_ids": list(selected_ids),
        "allocated_resource_units": allocated,
        "unallocated_resource_units": remaining,
        "open_problem_coverage": list(covered),
        "uncovered_open_problems": list(uncovered),
        "methodology": methodology, "limitations": list(limitations),
    }
    return PrioritizationReport(
        plan_id=plan_id, resource_budget_units=float(resource_budget_units),
        scores=tuple(scores), selected_opportunity_ids=selected_ids,
        allocated_resource_units=allocated, unallocated_resource_units=remaining,
        open_problem_coverage=covered, uncovered_open_problems=uncovered,
        methodology=methodology, limitations=limitations,
        report_sha256=_digest(payload),
    )


def validate_prioritization_report(report: PrioritizationReport) -> None:
    if not isinstance(report, PrioritizationReport):
        raise ValueError("PrioritizationReport required")
    if not report.scores:
        raise ValueError("prioritization report must contain scores")
    if report.resource_budget_units < 0 or report.allocated_resource_units < 0 or report.unallocated_resource_units < 0:
        raise ValueError("resource totals cannot be negative")
    if abs(report.allocated_resource_units + report.unallocated_resource_units - report.resource_budget_units) > 1e-8:
        raise ValueError("resource budget reconciliation mismatch")
    if len({x.opportunity_id for x in report.scores}) != len(report.scores):
        raise ValueError("duplicate opportunity score")
    expected_order = sorted(report.scores, key=lambda x: (-x.priority_score, -x.weighted_merit, x.opportunity_id))
    if list(report.scores) != expected_order:
        raise ValueError("scores are not in canonical priority order")
    if tuple(x.rank for x in report.scores) != tuple(range(1, len(report.scores) + 1)):
        raise ValueError("rank sequence is invalid")
    for item in report.scores:
        payload = {k: v for k, v in asdict(item).items() if k != "score_sha256"}
        if _digest(payload) != item.score_sha256:
            raise ValueError("opportunity score digest mismatch")
    selected = tuple(x.opportunity_id for x in report.scores if x.selected_within_budget)
    if selected != report.selected_opportunity_ids:
        raise ValueError("selected opportunity list mismatch")
    if abs(sum(x.estimated_resource_units for x in report.scores if x.selected_within_budget) - report.allocated_resource_units) > 1e-8:
        raise ValueError("selected resource allocation mismatch")
    covered = tuple(sorted({x.problem_id for x in report.scores if x.selected_within_budget}))
    if covered != report.open_problem_coverage:
        raise ValueError("open-problem coverage mismatch")
    uncovered = tuple(x for x in OPEN_PROBLEM_IDS if x not in covered)
    if uncovered != report.uncovered_open_problems:
        raise ValueError("uncovered open-problem list mismatch")
    payload = {
        "plan_id": report.plan_id,
        "resource_budget_units": report.resource_budget_units,
        "scores": [asdict(x) for x in report.scores],
        "selected_opportunity_ids": list(report.selected_opportunity_ids),
        "allocated_resource_units": report.allocated_resource_units,
        "unallocated_resource_units": report.unallocated_resource_units,
        "open_problem_coverage": list(report.open_problem_coverage),
        "uncovered_open_problems": list(report.uncovered_open_problems),
        "methodology": report.methodology,
        "limitations": list(report.limitations),
    }
    if _digest(payload) != report.report_sha256:
        raise ValueError("prioritization report digest mismatch")
