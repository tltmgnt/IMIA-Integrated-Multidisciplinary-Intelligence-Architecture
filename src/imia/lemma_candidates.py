"""Deterministic candidate intake; no theorem proving or semantic validation."""
from dataclasses import asdict
import hashlib
from imia.lemma_review import Review, validate_reviews


def generate_candidates(specifications: list[dict], strategies: list[dict]) -> list[Review]:
    """Convert explicitly supplied draft lemmas into review records."""
    graphs = {}
    nodes = {}
    for graph in strategies:
        pid = graph["problem_id"]
        if pid in graphs:
            raise ValueError("duplicate strategy")
        graphs[pid] = graph
        nodes[pid] = {n["id"] for n in graph["nodes"]}
    result = []
    seen = set()
    for spec in specifications:
        pid = spec["problem_id"]
        if pid in seen or pid not in graphs:
            raise ValueError("duplicate or unknown specification")
        seen.add(pid)
        graph = graphs[pid]
        if spec["source_sha256"] != graph["source_sha256"]:
            raise ValueError("source digest mismatch")
        if spec["status"] != "DRAFT" or graph["status"] != "DRAFT":
            raise ValueError("draft inputs required")
        root = graph["root"]
        if root not in nodes[pid]:
            raise ValueError("missing root")
        lemmas = spec.get("lemmas", [])
        if not isinstance(lemmas, (list, tuple)):
            raise ValueError("lemmas must be a sequence")
        for statement in lemmas:
            if not isinstance(statement, str) or not statement.strip():
                raise ValueError("empty lemma")
            statement = statement.strip()
            digest = hashlib.sha256((pid + "\0" + statement).encode()).hexdigest()
            result.append(Review("lemma-" + digest, pid, statement, root))
    validate_reviews(result, nodes)
    return sorted(result, key=lambda r: (r.problem_id, r.candidate_id))


def evaluate_candidate(review: Review) -> dict:
    """Report evidence presence, not truth or mathematical correctness."""
    return {"candidate_id": review.candidate_id, "problem_id": review.problem_id,
            "status": review.status, "evidence_count": len(review.evidence),
            "counterexample_count": len(review.counterexamples),
            "assessment": "REQUIRES_INDEPENDENT_REVIEW",
            "proof_validity": "NOT_ASSESSED"}


# Milestone 137: registry-backed structural lemma candidates.
from dataclasses import dataclass
from math import isfinite

from imia.proof_decomposition import Decomposition, assess
from imia.proof_gap import analyze_gaps
from imia.proof_obligations import Obligation, validate_registry
from imia.investigation_priority import Estimate


@dataclass(frozen=True)
class ObligationLemmaCandidate:
    parent_obligation: str
    lemma_obligation: str
    statement: str
    source_sha256: str
    assumptions: tuple[str, ...]
    structural_impact: int
    priority_score: float


@dataclass(frozen=True)
class ObligationCandidateReport:
    root: str
    candidates: tuple[ObligationLemmaCandidate, ...]
    unresolved_assumptions: tuple[str, ...]
    cycles: tuple[tuple[str, ...], ...]
    unestimated_parents: tuple[str, ...]
    excluded_unregistered: tuple[str, ...]
    status: str = "CANDIDATE_ONLY"
    proof_validity: str = "NOT_VERIFIED"


def generate_obligation_lemmas(
    items: list[Obligation],
    root: str,
    proposals: tuple[Decomposition, ...],
    estimates: dict[str, Estimate] | None = None,
    epsilon: float = 1e-6,
) -> ObligationCandidateReport:
    """Generate candidate lemmas from exact registered child statements.

    The routine is read-only. It does not synthesize statement text, verify
    parent-to-child implications, or change obligation review states.
    """
    if not isfinite(epsilon) or epsilon <= 0:
        raise ValueError("epsilon must be positive and finite")
    validate_registry(items)
    by_id = {item.id: item for item in items}
    if root not in by_id:
        raise ValueError("unknown root obligation")
    estimates = estimates or {}
    assessment = assess(root, proposals)
    reachable = {root, *assessment.reachable}
    if set(estimates) - reachable:
        raise ValueError("estimate for unrelated or unreachable parent")
    gap_report = analyze_gaps(items, root)
    impacts = {g.obligation: len(g.downstream) for g in gap_report.gaps}

    candidates = []
    excluded = set()
    unestimated = set()
    for proposal in proposals:
        if proposal.parent not in reachable:
            continue
        estimate = estimates.get(proposal.parent)
        if estimate is None:
            unestimated.add(proposal.parent)
            score = 0.0
        else:
            score = (impacts.get(proposal.parent, 0) * estimate.readiness
                     * estimate.value / (estimate.cost + epsilon))
            if not isfinite(score):
                raise ValueError("non-finite candidate priority")
        for child_id in proposal.children:
            child = by_id.get(child_id)
            if child is None:
                excluded.add(child_id)
                continue
            candidates.append(ObligationLemmaCandidate(
                parent_obligation=proposal.parent,
                lemma_obligation=child.id,
                statement=child.statement,
                source_sha256=child.source_sha256,
                assumptions=tuple(sorted(proposal.assumptions)),
                structural_impact=impacts.get(proposal.parent, 0),
                priority_score=score,
            ))
    candidates.sort(key=lambda c: (
        -c.priority_score, -c.structural_impact,
        c.parent_obligation, c.lemma_obligation,
    ))
    return ObligationCandidateReport(
        root=root,
        candidates=tuple(candidates),
        unresolved_assumptions=assessment.unresolved_assumptions,
        cycles=assessment.cycles,
        unestimated_parents=tuple(sorted(unestimated)),
        excluded_unregistered=tuple(sorted(excluded)),
    )
