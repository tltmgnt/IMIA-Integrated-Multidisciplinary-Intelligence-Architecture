"""IMIA Topological Intelligence Core.

Provides target-relative gap prioritization and finite simplicial homology.
It does not infer scientific truth, execute experiments, or implement persistent
homology.
"""
from dataclasses import dataclass
from itertools import combinations
from math import isfinite
from typing import Mapping, Sequence

from .topology import compare_topology


@dataclass(frozen=True)
class GapWeights:
    topology: float = 0.30
    constraints: float = 0.20
    evidence_deficiency: float = 0.20
    uncertainty: float = 0.15
    dependency_impact: float = 0.15

    def __post_init__(self):
        values = (self.topology, self.constraints, self.evidence_deficiency,
                  self.uncertainty, self.dependency_impact)
        if any(not isfinite(v) or v < 0 for v in values):
            raise ValueError("weights must be finite and non-negative")
        if abs(sum(values) - 1.0) > 1e-9:
            raise ValueError("weights must sum to 1")


def _unit(value, name):
    value = float(value)
    if not isfinite(value) or not 0 <= value <= 1:
        raise ValueError(f"{name} must be finite and between 0 and 1")
    return value


def _gid(kind, *parts):
    return ":".join([kind] + [str(p).replace(":", "_").replace("/", "_") for p in parts])


def analyze_topological_gaps(
    observed, target, *, evidence_refs=None, contradictory_evidence_refs=None,
    uncertainty=None, dependency_impact=None, weights=GapWeights(),
):
    """Compare systems and calculate a transparent, provisional GSI.

    Mappings are keyed by returned gap ID. Missing evidence and uncertainty are
    explicit unknowns. The target must be supplied by a researcher/domain adapter.
    """
    errors = observed.validate() + target.validate()
    if errors:
        raise ValueError("invalid system: " + "; ".join(errors))
    evidence_refs = evidence_refs or {}
    contradictory_evidence_refs = contradictory_evidence_refs or {}
    uncertainty = uncertainty or {}
    dependency_impact = dependency_impact or {}
    topology = compare_topology(observed, target)

    actual = {c.id: c.status for c in observed.constraints}
    desired = {c.id: c.status for c in target.constraints}
    constraint_ids = sorted(k for k, v in desired.items() if actual.get(k) != v)

    gaps = []
    for node in topology["missing_nodes"]:
        gaps.append({"id": _gid("missing-node", node), "kind": "missing_node", "subject": node})
    for src, dst, rel, directed in topology["missing_edges"]:
        gaps.append({"id": _gid("missing-edge", src, rel, dst, directed),
                     "kind": "missing_edge", "subject": [src, dst, rel, directed]})
    for cid in constraint_ids:
        gaps.append({"id": _gid("constraint-mismatch", cid),
                     "kind": "constraint_mismatch", "subject": cid})
    for node in topology["unexpected_nodes"]:
        gaps.append({"id": _gid("unexpected-node", node),
                     "kind": "unexpected_node", "subject": node})
    for src, dst, rel, directed in topology["unexpected_edges"]:
        gaps.append({"id": _gid("unexpected-edge", src, rel, dst, directed),
                     "kind": "unexpected_edge", "subject": [src, dst, rel, directed]})

    denom = max(topology["target_node_count"] + topology["observed_node_count"]
                + topology["target_edge_count"] + topology["observed_edge_count"], 1)
    structural = (len(topology["missing_nodes"]) + len(topology["unexpected_nodes"])
                  + len(topology["missing_edges"]) + len(topology["unexpected_edges"]))
    t = structural / denom
    c = len(constraint_ids) / max(len(set(actual) | set(desired)), 1)
    evidence_deficit, uncertainties, dependencies = [], [], []
    for gap in gaps:
        gid = gap["id"]
        refs = sorted(set(evidence_refs.get(gid, ())))
        contradictions = sorted(set(contradictory_evidence_refs.get(gid, ())))
        gap["evidence"] = {
            "status": "contradictory" if contradictions else ("linked" if refs else "unknown"),
            "supporting_refs": refs, "contradictory_refs": contradictions,
        }
        evidence_deficit.append(0.0 if refs else 1.0)
        if gid in uncertainty:
            value = _unit(uncertainty[gid], f"uncertainty[{gid}]")
            gap["uncertainty"] = {"status": "provided", "value": value}
        else:
            value = 1.0
            gap["uncertainty"] = {"status": "unknown", "value": None}
        uncertainties.append(value)
        if gid in dependency_impact:
            value = _unit(dependency_impact[gid], f"dependency_impact[{gid}]")
            gap["dependency_impact"] = {"status": "provided", "value": value}
        else:
            value = 0.0
            gap["dependency_impact"] = {"status": "unknown", "value": None}
        dependencies.append(value)
        gap["priority"] = "high" if gap["kind"] in {
            "missing_node", "missing_edge", "constraint_mismatch"
        } else "review"

    count = len(gaps)
    e = sum(evidence_deficit) / count if count else 0.0
    u = sum(uncertainties) / count if count else 0.0
    d = sum(dependencies) / count if count else 0.0
    components = {"topology": t, "constraints": c, "evidence_deficiency": e,
                  "uncertainty": u, "dependency_impact": d}
    score = 100 * (weights.topology*t + weights.constraints*c
                   + weights.evidence_deficiency*e + weights.uncertainty*u
                   + weights.dependency_impact*d)
    return {
        "metric": "imia_tic_gap_severity_v1", "score": round(score, 6),
        "score_scale": "0-100; higher means more unresolved target-relative discrepancy",
        "weights": {"topology": weights.topology, "constraints": weights.constraints,
                    "evidence_deficiency": weights.evidence_deficiency,
                    "uncertainty": weights.uncertainty,
                    "dependency_impact": weights.dependency_impact},
        "components": {k: round(v, 6) for k, v in components.items()},
        "coverage": {
            "gap_count": count,
            "evidence_linked": sum(g["evidence"]["status"] == "linked" for g in gaps),
            "evidence_unknown": sum(g["evidence"]["status"] == "unknown" for g in gaps),
            "contradictory": sum(g["evidence"]["status"] == "contradictory" for g in gaps),
            "uncertainty_unknown": sum(g["uncertainty"]["status"] == "unknown" for g in gaps),
            "dependency_impact_unknown": sum(
                g["dependency_impact"]["status"] == "unknown" for g in gaps
            ),
        },
        "gaps": gaps, "topology": topology,
        "interpretation": (
            "Provisional target-relative prioritization heuristic, not a probability "
            "or universal scientific distance. A missing target relation does not "
            "establish that the relation exists in nature."
        ),
        "scientific_truth_established": False,
    }


def build_gap_resolution_plan(gap_report):
    """Create a non-executing, review-gated task plan for reported gaps."""
    tasks = []
    for gap in gap_report.get("gaps", []):
        tasks.append({
            "gap_id": gap["id"], "status": "planned",
            "steps": [
                {"kind": "evidence_research", "status": "requires_execution"},
                {"kind": "hypothesis_review", "status": "requires_human_review"},
                {"kind": "computational_test", "status": "requires_method_and_budget"},
                {"kind": "formal_verification", "status": "only_if_formalizable"},
                {"kind": "independent_validation", "status": "required_before_acceptance"},
            ],
            "automatic_resolution": False,
        })
    return {"workflow": "imia_tic_gap_resolution_v1", "tasks": tasks,
            "knowledge_update": "manual_or_approved_external_workflow_only",
            "experiments_executed": False, "claims_promoted": False}


def _gf2_rank(columns):
    pivots = {}
    for value in columns:
        x = value
        while x:
            pivot = x.bit_length() - 1
            if pivot in pivots:
                x ^= pivots[pivot]
            else:
                pivots[pivot] = x
                break
    return len(pivots)


def simplicial_betti_numbers(simplices: Sequence[Sequence[str]]):
    """Compute finite simplicial homology over GF(2); not persistent homology."""
    normalized = {tuple(sorted(set(s))) for s in simplices}
    if any(not s for s in normalized):
        raise ValueError("simplices must be non-empty")
    if not normalized:
        return {"field": "GF(2)", "betti_numbers": {}, "simplex_counts": {}}
    for simplex in normalized:
        for size in range(1, len(simplex)):
            for face in combinations(simplex, size):
                if face not in normalized:
                    raise ValueError(f"simplicial complex is not closed; missing face {face}")
    max_dim = max(len(s) - 1 for s in normalized)
    by_dim = {d: sorted(s for s in normalized if len(s) - 1 == d)
              for d in range(max_dim + 1)}
    ranks = {}
    for dim in range(1, max_dim + 1):
        row_index = {s: i for i, s in enumerate(by_dim.get(dim - 1, []))}
        columns = []
        for simplex in by_dim.get(dim, []):
            boundary = 0
            for face in combinations(simplex, len(simplex) - 1):
                boundary ^= 1 << row_index[face]
            columns.append(boundary)
        ranks[dim] = _gf2_rank(columns)
    betti = {}
    for dim in range(max_dim + 1):
        value = (len(by_dim.get(dim, [])) - ranks.get(dim, 0)
                 - ranks.get(dim + 1, 0))
        if value:
            betti[str(dim)] = value
    return {"field": "GF(2)", "betti_numbers": betti,
            "simplex_counts": {str(k): len(v) for k, v in by_dim.items() if v},
            "method": "finite simplicial homology via boundary-matrix rank",
            "persistent_homology": False}
