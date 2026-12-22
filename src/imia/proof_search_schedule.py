"""Bounded, dependency-aware scheduling of candidate proof investigations.

A schedule is a plan, not an execution record or proof certificate.
"""
from dataclasses import dataclass
from math import isfinite

from imia.lemma_candidates import ObligationCandidateReport
from imia.proof_obligations import Obligation, validate_registry


@dataclass(frozen=True)
class SearchTask:
    candidate_id: str
    parent_obligation: str
    prerequisites: tuple[str, ...]
    assumptions: tuple[str, ...]
    priority_score: float
    wave: int


@dataclass(frozen=True)
class BlockedTask:
    candidate_id: str
    reasons: tuple[str, ...]


@dataclass(frozen=True)
class SearchSchedule:
    root: str
    tasks: tuple[SearchTask, ...]
    blocked: tuple[BlockedTask, ...]
    deferred_by_budget: tuple[str, ...]
    max_attempts: int
    max_per_wave: int
    status: str = "PLAN_ONLY"
    proof_validity: str = "NOT_VERIFIED"


def schedule_proof_search(
    items: list[Obligation],
    report: ObligationCandidateReport,
    max_attempts: int = 20,
    max_per_wave: int = 4,
    available_prerequisites: frozenset[str] = frozenset(),
    available_assumptions: frozenset[str] = frozenset(),
) -> SearchSchedule:
    """Create deterministic work waves without claiming prerequisite completion.

    A candidate dependency must either be another candidate (scheduled in an
    earlier wave) or be explicitly supplied as an available prerequisite.
    Candidate assumptions likewise require explicit caller-supplied availability.
    The scheduler never mutates obligations or launches proof-search execution.
    """
    if max_attempts < 0 or max_per_wave < 1:
        raise ValueError("max_attempts must be nonnegative and max_per_wave positive")
    validate_registry(items)
    by_id = {item.id: item for item in items}
    if report.root not in by_id:
        raise ValueError("unknown schedule root")
    if not isinstance(available_prerequisites, frozenset):
        raise ValueError("available_prerequisites must be a frozenset")
    if not isinstance(available_assumptions, frozenset):
        raise ValueError("available_assumptions must be a frozenset")
    if available_prerequisites - set(by_id):
        raise ValueError("unknown available prerequisite")
    candidates = {}
    for candidate in report.candidates:
        key = candidate.lemma_obligation
        if key not in by_id:
            raise ValueError("candidate is not in the obligation registry")
        if key in candidates:
            raise ValueError("duplicate candidate obligation")
        if not isfinite(candidate.priority_score) or candidate.priority_score < 0:
            raise ValueError("candidate priority must be finite and nonnegative")
        candidates[key] = candidate

    blocked_reasons = {}
    candidate_ids = set(candidates)
    for key, candidate in candidates.items():
        reasons = set()
        if report.cycles:
            reasons.add("DECOMPOSITION_CYCLE")
        missing = set(by_id[key].dependencies) - candidate_ids - set(available_prerequisites)
        if missing:
            reasons.update("MISSING_PREREQUISITE:" + dep for dep in missing)
        unresolved = set(candidate.assumptions) - set(available_assumptions)
        if unresolved:
            reasons.update("UNAVAILABLE_ASSUMPTION:" + assumption for assumption in unresolved)
        if reasons:
            blocked_reasons[key] = tuple(sorted(reasons))

    scheduled = set()
    tasks = []
    wave = 0
    while len(tasks) < max_attempts:
        ready = []
        for key, candidate in candidates.items():
            if key in scheduled or key in blocked_reasons:
                continue
            deps = set(by_id[key].dependencies)
            internal = deps & candidate_ids
            if internal <= scheduled:
                ready.append(candidate)
        if not ready:
            break
        ready.sort(key=lambda c: (-c.priority_score, -c.structural_impact,
                                  c.parent_obligation, c.lemma_obligation))
        slots = min(max_per_wave, max_attempts - len(tasks))
        selected = ready[:slots]
        for candidate in selected:
            key = candidate.lemma_obligation
            prerequisites = tuple(sorted(by_id[key].dependencies))
            tasks.append(SearchTask(
                candidate_id=key,
                parent_obligation=candidate.parent_obligation,
                prerequisites=prerequisites,
                assumptions=tuple(sorted(candidate.assumptions)),
                priority_score=candidate.priority_score,
                wave=wave,
            ))
            scheduled.add(key)
        wave += 1

    blocked = tuple(BlockedTask(k, blocked_reasons[k])
                    for k in sorted(blocked_reasons))
    deferred = tuple(sorted(candidate_ids - scheduled - set(blocked_reasons)))
    return SearchSchedule(
        root=report.root,
        tasks=tuple(tasks),
        blocked=blocked,
        deferred_by_budget=deferred,
        max_attempts=max_attempts,
        max_per_wave=max_per_wave,
    )
