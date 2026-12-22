"""Integrated read-only structural discovery pipeline.

Composes existing IMIA analyses into one reproducible report. It plans and
organizes candidate investigations; it does not execute or prove mathematics.
"""
from dataclasses import dataclass

from .candidate_refinement import RefinementRegistry, validate_registry as validate_refinements
from .investigation_priority import Estimate, PriorityReport, rank_investigations
from .lemma_candidates import (
    ObligationCandidateReport, generate_obligation_lemmas,
)
from .obligation_frontier import Frontier, analyze_frontier
from .proof_decomposition import Assessment, Decomposition, assess
from .proof_gap import GapReport, analyze_gaps
from .proof_obligations import Obligation, validate_registry
from .proof_search_schedule import SearchSchedule, schedule_proof_search


@dataclass(frozen=True)
class DiscoveryPipelineReport:
    root: str
    frontier: Frontier
    gaps: GapReport
    decomposition: Assessment
    priorities: PriorityReport
    candidates: ObligationCandidateReport
    schedule: SearchSchedule
    refinement_count: int
    stages: tuple[str, ...] = (
        "REGISTRY_VALIDATED",
        "FRONTIER_ANALYZED",
        "GAPS_ANALYZED",
        "DECOMPOSITION_ASSESSED",
        "CANDIDATES_GENERATED",
        "SEARCH_SCHEDULED",
        "REFINEMENT_HISTORY_VALIDATED",
    )
    status: str = "STRUCTURAL_PLAN_ONLY"
    proof_validity: str = "NOT_VERIFIED"


def run_structural_discovery(
    items: list[Obligation],
    root: str,
    proposals: tuple[Decomposition, ...],
    estimates: dict[str, Estimate] | None = None,
    refinement_registry: RefinementRegistry | None = None,
    available_prerequisites: frozenset[str] = frozenset(),
    available_assumptions: frozenset[str] = frozenset(),
    max_attempts: int = 20,
    max_per_wave: int = 4,
) -> DiscoveryPipelineReport:
    """Run structural analyses and produce a bounded plan without side effects.

    Candidate statements are copied only from registered obligation records.
    Refinement history is validated and counted; it never upgrades candidate or
    obligation status. Prerequisite availability is caller-declared, not inferred.
    """
    validate_registry(items)
    history = refinement_registry or RefinementRegistry()
    validate_refinements(history)

    frontier = analyze_frontier(items, root)
    gaps = analyze_gaps(items, root)
    decomposition = assess(root, proposals)
    priorities = rank_investigations(items, root, estimates or {})
    candidates = generate_obligation_lemmas(
        items, root, proposals, estimates or {},
    )
    schedule = schedule_proof_search(
        items, candidates,
        max_attempts=max_attempts,
        max_per_wave=max_per_wave,
        available_prerequisites=available_prerequisites,
        available_assumptions=available_assumptions,
    )
    return DiscoveryPipelineReport(
        root=root,
        frontier=frontier,
        gaps=gaps,
        decomposition=decomposition,
        priorities=priorities,
        candidates=candidates,
        schedule=schedule,
        refinement_count=len(history.revisions),
    )
