"""IMIA Topological Intelligence Core.

Provides target-relative gap prioritization and finite simplicial homology.
It does not infer scientific truth or execute experiments.
"""
from dataclasses import dataclass
from itertools import combinations
from math import comb, isfinite
from typing import Sequence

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
        evidence_deficit.append(0.0 if refs and not contradictions else 1.0)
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



def analyze_gap_weight_sensitivity(gap_report, weight_scenarios: Sequence[GapWeights]):
    """Rank reported gaps under alternative GSI weights.

    This is a per-gap diagnostic decomposition, not a recalculation of the
    aggregate system-level GSI. Each gap receives binary topology/constraint
    indicators plus its evidence, uncertainty and dependency values. Unknown
    uncertainty is conservatively 1; unknown dependency impact is 0.
    """
    if not isinstance(gap_report, dict) or gap_report.get("metric") != "imia_tic_gap_severity_v1":
        raise ValueError("gap_report must be an imia_tic_gap_severity_v1 report")
    if isinstance(weight_scenarios, (str, bytes)) or not isinstance(weight_scenarios, Sequence):
        raise ValueError("weight_scenarios must be a non-empty sequence of GapWeights")
    scenarios = list(weight_scenarios)
    if not scenarios or any(not isinstance(item, GapWeights) for item in scenarios):
        raise ValueError("weight_scenarios must contain at least one GapWeights value")

    gaps = gap_report.get("gaps")
    if not isinstance(gaps, list):
        raise ValueError("gap_report.gaps must be a list")
    seen = set()
    features = {}
    for index, gap in enumerate(gaps):
        if not isinstance(gap, dict):
            raise ValueError(f"gap_report.gaps[{index}] must be an object")
        gap_id = gap.get("id")
        kind = gap.get("kind")
        if not isinstance(gap_id, str) or not gap_id or gap_id in seen:
            raise ValueError("gap IDs must be unique non-empty strings")
        seen.add(gap_id)
        if kind not in {
            "missing_node", "missing_edge", "unexpected_node", "unexpected_edge",
            "constraint_mismatch",
        }:
            raise ValueError(f"gap {gap_id} has an unsupported kind")
        evidence = gap.get("evidence")
        uncertainty = gap.get("uncertainty")
        dependency = gap.get("dependency_impact")
        if not isinstance(evidence, dict) or evidence.get("status") not in {
            "linked", "unknown", "contradictory",
        }:
            raise ValueError(f"gap {gap_id} has invalid evidence status")
        if not isinstance(uncertainty, dict) or uncertainty.get("status") not in {
            "provided", "unknown",
        }:
            raise ValueError(f"gap {gap_id} has invalid uncertainty status")
        if not isinstance(dependency, dict) or dependency.get("status") not in {
            "provided", "unknown",
        }:
            raise ValueError(f"gap {gap_id} has invalid dependency-impact status")
        uncertainty_value = (
            _unit(uncertainty.get("value"), f"gap {gap_id} uncertainty")
            if uncertainty["status"] == "provided" else 1.0
        )
        dependency_value = (
            _unit(dependency.get("value"), f"gap {gap_id} dependency impact")
            if dependency["status"] == "provided" else 0.0
        )
        features[gap_id] = {
            "topology": float(kind in {
                "missing_node", "missing_edge", "unexpected_node", "unexpected_edge",
            }),
            "constraints": float(kind == "constraint_mismatch"),
            "evidence_deficiency": float(evidence["status"] != "linked"),
            "uncertainty": uncertainty_value,
            "dependency_impact": dependency_value,
        }

    scenario_reports = []
    scores_by_gap = {gap_id: [] for gap_id in features}
    ranks_by_gap = {gap_id: [] for gap_id in features}
    for index, weights in enumerate(scenarios, start=1):
        weight_map = {
            "topology": weights.topology,
            "constraints": weights.constraints,
            "evidence_deficiency": weights.evidence_deficiency,
            "uncertainty": weights.uncertainty,
            "dependency_impact": weights.dependency_impact,
        }
        ranked = []
        for gap_id, values in features.items():
            score = 100.0 * sum(weight_map[key] * values[key] for key in weight_map)
            score = round(score, 6)
            scores_by_gap[gap_id].append(score)
            ranked.append({"gap_id": gap_id, "score": score})
        ranked.sort(key=lambda item: (-item["score"], item["gap_id"]))
        for rank, item in enumerate(ranked, start=1):
            ranks_by_gap[item["gap_id"]].append(rank)
        scenario_reports.append({
            "scenario": f"scenario_{index}",
            "weights": weight_map,
            "ranking": [
                {"rank": rank, **item}
                for rank, item in enumerate(ranked, start=1)
            ],
        })

    sensitivity = {}
    for gap_id in features:
        scores = scores_by_gap[gap_id]
        ranks = ranks_by_gap[gap_id]
        sensitivity[gap_id] = {
            "score_min": min(scores),
            "score_max": max(scores),
            "rank_min": min(ranks),
            "rank_max": max(ranks),
            "rank_range": max(ranks) - min(ranks),
        }
    return {
        "analysis": "imia_tic_gsi_weight_sensitivity_v1",
        "scenario_count": len(scenarios),
        "gap_count": len(features),
        "scenarios": scenario_reports,
        "per_gap_sensitivity": sensitivity,
        "interpretation": (
            "Per-gap diagnostic rankings under caller-supplied weight scenarios. "
            "This is not aggregate GSI recalibration, empirical weight calibration, "
            "probability, or scientific validation. Scenario choice is user-defined."
        ),
        "weights_calibrated": False,
        "scientific_truth_established": False,
    }



def _average_ranks(values):
    """Return one-based average ranks, preserving ties without arbitrary order."""
    ordered = sorted(range(len(values)), key=lambda index: values[index])
    ranks = [0.0] * len(values)
    start = 0
    while start < len(ordered):
        end = start + 1
        while end < len(ordered) and values[ordered[end]] == values[ordered[start]]:
            end += 1
        average = ((start + 1) + end) / 2.0
        for position in range(start, end):
            ranks[ordered[position]] = average
        start = end
    return ranks


def _spearman_rank_correlation(predicted, labelled):
    """Spearman correlation with average ranks; undefined for constant ranks."""
    left = _average_ranks(predicted)
    right = _average_ranks(labelled)
    left_mean = sum(left) / len(left)
    right_mean = sum(right) / len(right)
    covariance = sum((a - left_mean) * (b - right_mean) for a, b in zip(left, right))
    left_ss = sum((a - left_mean) ** 2 for a in left)
    right_ss = sum((b - right_mean) ** 2 for b in right)
    if left_ss == 0 or right_ss == 0:
        return None
    return covariance / (left_ss * right_ss) ** 0.5


def evaluate_gap_priority_weights(
    cases: Sequence[dict],
    weight_scenarios: Sequence[GapWeights],
    *,
    evaluation_split="test",
    top_k=3,
):
    """Evaluate candidate GSI weights against human-labelled gap priorities.

    Each case has case_id, domain, split (train/validation/test), a TIC gap
    report, and a human_priorities mapping for every gap ID. Larger numeric
    priorities mean more urgent. Case IDs must be disjoint across splits.
    Scenarios are evaluated, never fitted or selected, by this function.
    """
    if isinstance(cases, (str, bytes)) or not isinstance(cases, Sequence) or not cases:
        raise ValueError("cases must be a non-empty sequence")
    if isinstance(weight_scenarios, (str, bytes)) or not isinstance(weight_scenarios, Sequence):
        raise ValueError("weight_scenarios must be a non-empty sequence")
    scenarios = list(weight_scenarios)
    if not scenarios or any(not isinstance(item, GapWeights) for item in scenarios):
        raise ValueError("weight_scenarios must contain at least one GapWeights value")
    if evaluation_split not in {"validation", "test"}:
        raise ValueError("evaluation_split must be 'validation' or 'test'")
    if isinstance(top_k, bool) or not isinstance(top_k, int) or top_k < 1:
        raise ValueError("top_k must be a positive integer")

    normalized = []
    seen_case_ids = set()
    split_counts = {"train": 0, "validation": 0, "test": 0}
    for index, case in enumerate(cases):
        if not isinstance(case, dict):
            raise ValueError(f"cases[{index}] must be an object")
        case_id, domain, split = case.get("case_id"), case.get("domain"), case.get("split")
        if not isinstance(case_id, str) or not case_id.strip() or case_id in seen_case_ids:
            raise ValueError("case_id values must be unique non-empty strings across splits")
        if not isinstance(domain, str) or not domain.strip():
            raise ValueError(f"case {case_id} must have a non-empty domain")
        if split not in split_counts:
            raise ValueError(f"case {case_id} split must be train, validation, or test")
        seen_case_ids.add(case_id)
        split_counts[split] += 1

        report = case.get("gap_report")
        labels = case.get("human_priorities")
        if not isinstance(report, dict) or report.get("metric") != "imia_tic_gap_severity_v1":
            raise ValueError(f"case {case_id} has an invalid gap_report")
        gaps = report.get("gaps")
        if not isinstance(gaps, list) or len(gaps) < 2:
            raise ValueError(f"case {case_id} must contain at least two labelled gaps")
        if not isinstance(labels, dict):
            raise ValueError(f"case {case_id} human_priorities must be a mapping")
        gap_ids = [gap.get("id") if isinstance(gap, dict) else None for gap in gaps]
        if any(not isinstance(gap_id, str) or not gap_id for gap_id in gap_ids):
            raise ValueError(f"case {case_id} contains an invalid gap ID")
        if len(set(gap_ids)) != len(gap_ids) or set(labels) != set(gap_ids):
            raise ValueError(f"case {case_id} labels must cover every gap exactly once")
        priorities = {}
        for gap_id in gap_ids:
            value = labels[gap_id]
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not isfinite(value):
                raise ValueError(f"case {case_id} priority for {gap_id} must be finite numeric")
            priorities[gap_id] = float(value)
        normalized.append({
            "case_id": case_id, "domain": domain, "split": split,
            "gap_report": report, "human_priorities": priorities,
        })

    if any(split_counts[split] == 0 for split in ("train", "validation", "test")):
        raise ValueError("cases must include disjoint train, validation, and test splits")
    selected = [case for case in normalized if case["split"] == evaluation_split]
    if not selected:
        raise ValueError(f"no cases available in {evaluation_split} split")

    def summarize(rows):
        correlations = [row["spearman_rho"] for row in rows if row["spearman_rho"] is not None]
        overlaps = [row["top_k_overlap"] for row in rows]
        return {
            "case_count": len(rows),
            "spearman_defined_case_count": len(correlations),
            "spearman_undefined_case_count": len(rows) - len(correlations),
            "macro_spearman_rho": sum(correlations) / len(correlations) if correlations else None,
            "macro_top_k_overlap": sum(overlaps) / len(overlaps) if overlaps else None,
        }

    scenario_results = []
    for scenario_index, weights in enumerate(scenarios, start=1):
        rows = []
        for case in selected:
            diagnostic = analyze_gap_weight_sensitivity(case["gap_report"], [weights])
            ranking = diagnostic["scenarios"][0]["ranking"]
            predicted_scores = {item["gap_id"]: item["score"] for item in ranking}
            gap_ids = sorted(case["human_priorities"])
            predicted = [predicted_scores[gap_id] for gap_id in gap_ids]
            labelled = [case["human_priorities"][gap_id] for gap_id in gap_ids]
            k = min(top_k, len(gap_ids))
            predicted_top = {
                item["gap_id"] for item in sorted(
                    ranking, key=lambda item: (-item["score"], item["gap_id"])
                )[:k]
            }
            labelled_top = set(sorted(
                gap_ids, key=lambda gap_id: (-case["human_priorities"][gap_id], gap_id)
            )[:k])
            rows.append({
                "case_id": case["case_id"], "domain": case["domain"],
                "gap_count": len(gap_ids),
                "spearman_rho": _spearman_rank_correlation(predicted, labelled),
                "top_k": k, "top_k_overlap": len(predicted_top & labelled_top) / k,
                "predicted_top_gap_ids": sorted(predicted_top),
                "labelled_top_gap_ids": sorted(labelled_top),
            })
        domains = {
            domain: summarize([row for row in rows if row["domain"] == domain])
            for domain in sorted({row["domain"] for row in rows})
        }
        scenario_results.append({
            "scenario": f"scenario_{scenario_index}",
            "weights": {
                "topology": weights.topology, "constraints": weights.constraints,
                "evidence_deficiency": weights.evidence_deficiency,
                "uncertainty": weights.uncertainty,
                "dependency_impact": weights.dependency_impact,
            },
            "summary": summarize(rows), "by_domain": domains, "cases": rows,
        })

    return {
        "evaluation": "imia_tic_gsi_heldout_priority_evaluation_v1",
        "evaluation_split": evaluation_split, "top_k_requested": top_k,
        "split_case_counts": split_counts, "evaluated_case_count": len(selected),
        "scenario_count": len(scenarios), "scenarios": scenario_results,
        "metric_definitions": {
            "spearman_rho": "Per-case Spearman rank correlation using average ranks for ties; null when either ranking is constant.",
            "macro_spearman_rho": "Unweighted mean across cases with defined Spearman correlation; not pooled across gaps.",
            "top_k_overlap": "Intersection size of predicted and human top-k gap sets divided by k; ties are broken by gap ID.",
            "macro_top_k_overlap": "Unweighted mean of per-case top-k overlap.",
        },
        "protocol": {
            "candidate_weights_fitted": False, "candidate_weights_selected": False,
            "only_requested_split_scored": True, "case_ids_disjoint_across_splits": True,
            "human_priority_direction": "larger numeric value means more urgent",
            "domain_stratified_reporting": True,
            "recommended_use": "Fit externally on training data, select on validation data, then evaluate the locked candidate on test once.",
        },
        "weights_calibrated": False, "scientific_truth_established": False,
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



def persistent_homology(filtered_simplices: Sequence[tuple[Sequence[str], float]]):
    """Compute persistence intervals for a finite filtered simplicial complex over GF(2).

    Each item is (simplex, filtration_value). Every non-empty face must be
    present and its filtration value must be no greater than the coface's.
    This implements standard column reduction of the boundary matrix. It is
    suitable for small/medium reference fixtures, not optimized large-scale
    scientific workloads.
    """
    filtration = {}
    for simplex, value in filtered_simplices:
        normalized = tuple(sorted(set(simplex)))
        if not normalized:
            raise ValueError("simplices must be non-empty")
        value = float(value)
        if not isfinite(value):
            raise ValueError("filtration values must be finite")
        if normalized in filtration:
            raise ValueError(f"duplicate simplex: {normalized}")
        filtration[normalized] = value

    if not filtration:
        return {"field": "GF(2)", "intervals": [], "method": "boundary-matrix reduction"}

    for simplex, value in filtration.items():
        for size in range(1, len(simplex)):
            for face in combinations(simplex, size):
                if face not in filtration:
                    raise ValueError(f"filtered complex is not closed; missing face {face}")
                if filtration[face] > value:
                    raise ValueError(
                        f"filtration is not monotone: face {face} enters after {simplex}"
                    )

    ordered = sorted(filtration, key=lambda s: (filtration[s], len(s), s))
    index = {simplex: i for i, simplex in enumerate(ordered)}
    reduced_columns = {}
    pivot_to_column = {}
    creator_indices = set()
    deaths = {}

    for column_index, simplex in enumerate(ordered):
        if len(simplex) == 1:
            boundary = 0
        else:
            boundary = 0
            for face in combinations(simplex, len(simplex) - 1):
                boundary ^= 1 << index[face]

        reduced = boundary
        while reduced:
            pivot = reduced.bit_length() - 1
            previous = pivot_to_column.get(pivot)
            if previous is None:
                break
            reduced ^= reduced_columns[previous]

        reduced_columns[column_index] = reduced
        if reduced:
            pivot = reduced.bit_length() - 1
            pivot_to_column[pivot] = column_index
            deaths[pivot] = filtration[simplex]
        else:
            creator_indices.add(column_index)

    intervals = []
    for creator in sorted(creator_indices):
        simplex = ordered[creator]
        birth = filtration[simplex]
        death = deaths.get(creator)
        intervals.append({
            "dimension": len(simplex) - 1,
            "birth": birth,
            "death": death,
            "persistence": None if death is None else death - birth,
            "essential": death is None,
            "birth_simplex": list(simplex),
        })

    intervals.sort(key=lambda item: (
        item["dimension"], item["birth"],
        float("inf") if item["death"] is None else item["death"],
        item["birth_simplex"],
    ))
    return {
        "field": "GF(2)",
        "interval_convention": "[birth, death); null death means essential",
        "intervals": intervals,
        "method": "standard filtered boundary-matrix column reduction",
        "simplex_count": len(ordered),
        "persistent_homology": True,
    }



def _normalize_persistence_diagram(report, name):
    if not isinstance(report, dict) or not isinstance(report.get("intervals"), list):
        raise ValueError(f"{name} must be a persistent_homology report with intervals")
    grouped = {}
    for index, interval in enumerate(report["intervals"]):
        if not isinstance(interval, dict):
            raise ValueError(f"{name}.intervals[{index}] must be a mapping")
        dimension = interval.get("dimension")
        birth = interval.get("birth")
        death = interval.get("death")
        if isinstance(dimension, bool) or not isinstance(dimension, int) or dimension < 0:
            raise ValueError(f"{name}.intervals[{index}].dimension must be a non-negative integer")
        try:
            birth = float(birth)
            death = None if death is None else float(death)
        except (TypeError, ValueError):
            raise ValueError(f"{name}.intervals[{index}] must have numeric birth/death")
        if not isfinite(birth) or (death is not None and (
            not isfinite(death) or death < birth
        )):
            raise ValueError(f"{name}.intervals[{index}] has invalid birth/death values")
        if "essential" in interval and bool(interval["essential"]) != (death is None):
            raise ValueError(f"{name}.intervals[{index}].essential conflicts with death")
        grouped.setdefault(dimension, []).append((birth, death))
    return grouped


def _has_perfect_matching(adjacency, right_count):
    """Deterministic augmenting-path bipartite matching."""
    matched = [-1] * right_count

    def augment(left, seen):
        for right in adjacency[left]:
            if seen[right]:
                continue
            seen[right] = True
            if matched[right] == -1 or augment(matched[right], seen):
                matched[right] = left
                return True
        return False

    for left in range(len(adjacency)):
        if not augment(left, [False] * right_count):
            return False
    return True


def _bottleneck_finite_distance(left, right):
    """Exact bottleneck matching with diagonal matches in the L-infinity norm."""
    left_count, right_count = len(left), len(right)
    if not left_count and not right_count:
        return 0.0

    candidates = {0.0}
    for birth, death in left + right:
        candidates.add((death - birth) / 2.0)
    for a in left:
        for b in right:
            candidates.add(max(abs(a[0] - b[0]), abs(a[1] - b[1])))
    ordered = sorted(candidates)

    def feasible(threshold):
        # Left side: real points from A, then one diagonal dummy per B point.
        # Right side: real points from B, then one diagonal dummy per A point.
        adjacency = []
        for i, a in enumerate(left):
            edges = [
                j for j, b in enumerate(right)
                if max(abs(a[0] - b[0]), abs(a[1] - b[1])) <= threshold
            ]
            if (a[1] - a[0]) / 2.0 <= threshold:
                edges.append(right_count + i)
            adjacency.append(edges)
        for j, b in enumerate(right):
            edges = []
            if (b[1] - b[0]) / 2.0 <= threshold:
                edges.append(j)
            edges.extend(right_count + i for i in range(left_count))
            adjacency.append(edges)
        return _has_perfect_matching(adjacency, left_count + right_count)

    low, high = 0, len(ordered) - 1
    while low < high:
        middle = (low + high) // 2
        if feasible(ordered[middle]):
            high = middle
        else:
            low = middle + 1
    return ordered[low]


def _diagram_bottleneck_distance(left, right):
    dimensions = sorted(set(left) | set(right))
    per_dimension = {}
    for dimension in dimensions:
        a = left.get(dimension, [])
        b = right.get(dimension, [])
        essential_a = [birth for birth, death in a if death is None]
        essential_b = [birth for birth, death in b if death is None]
        if len(essential_a) != len(essential_b):
            per_dimension[str(dimension)] = float("inf")
            continue
        essential_distance = 0.0
        if essential_a:
            # Essential classes cannot be matched to the diagonal. Their
            # one-dimensional birth coordinates are matched bottleneck-wise.
            costs = sorted(abs(x - y) for x in essential_a for y in essential_b)
            low, high = 0, len(costs) - 1

            def essential_feasible(threshold):
                adjacency = [
                    [j for j, y in enumerate(essential_b) if abs(x - y) <= threshold]
                    for x in essential_a
                ]
                return _has_perfect_matching(adjacency, len(essential_b))

            while low < high:
                middle = (low + high) // 2
                if essential_feasible(costs[middle]):
                    high = middle
                else:
                    low = middle + 1
            essential_distance = costs[low]
        finite_a = [(birth, death) for birth, death in a if death is not None]
        finite_b = [(birth, death) for birth, death in b if death is not None]
        finite_distance = _bottleneck_finite_distance(finite_a, finite_b)
        per_dimension[str(dimension)] = max(essential_distance, finite_distance)
    distance = max(per_dimension.values(), default=0.0)
    return distance, per_dimension


def compare_persistence_diagrams(
    left_report, right_report, *, uncertainty_left=None, uncertainty_right=None,
):
    """Compare persistence diagrams using the exact bottleneck distance.

    Input reports are outputs of persistent_homology. Finite points use the
    L-infinity cost; matching a finite point to the diagonal costs half its
    persistence. Essential classes may only match essential classes of the
    same homological dimension, at the absolute difference of birth values.
    Unequal essential-class counts therefore produce infinite distance.

    Optional uncertainty sequences align with each report's interval order.
    Each non-negative radius is a conservative L-infinity bound on that
    interval's birth/death coordinates (birth only for essential classes).
    When both are supplied, the result includes conservative distance bounds;
    when absent, uncertainty is explicitly unknown and no value is fabricated.
    """
    left = _normalize_persistence_diagram(left_report, "left_report")
    right = _normalize_persistence_diagram(right_report, "right_report")
    distance, per_dimension = _diagram_bottleneck_distance(left, right)

    def radii(values, report, name):
        if values is None:
            return None
        if len(values) != len(report["intervals"]):
            raise ValueError(f"{name} must align with the report interval order")
        result = []
        for index, value in enumerate(values):
            try:
                radius = float(value)
            except (TypeError, ValueError):
                raise ValueError(f"{name}[{index}] must be numeric")
            if not isfinite(radius) or radius < 0:
                raise ValueError(f"{name}[{index}] must be finite and non-negative")
            result.append(radius)
        return result

    left_radii = radii(uncertainty_left, left_report, "uncertainty_left")
    right_radii = radii(uncertainty_right, right_report, "uncertainty_right")
    infinite = not isfinite(distance)
    if left_radii is None or right_radii is None:
        uncertainty = {
            "status": "unknown",
            "distance_lower_bound": None,
            "distance_upper_bound": None,
            "interpretation": "Provide both per-interval uncertainty sequences to calculate bounds.",
        }
    elif infinite:
        uncertainty = {
            "status": "unbounded",
            "distance_lower_bound": None,
            "distance_upper_bound": None,
            "interpretation": "Unequal essential-class counts make the bottleneck distance infinite.",
        }
    else:
        perturbation_bound = max(left_radii, default=0.0) + max(right_radii, default=0.0)
        uncertainty = {
            "status": "bounded",
            "left_max_radius": max(left_radii, default=0.0),
            "right_max_radius": max(right_radii, default=0.0),
            "distance_lower_bound": max(0.0, distance - perturbation_bound),
            "distance_upper_bound": distance + perturbation_bound,
            "interpretation": (
                "Conservative bottleneck-distance bounds from supplied L-infinity "
                "coordinate-error radii; these are not statistical confidence intervals."
            ),
        }
    return {
        "metric": "bottleneck_l_infinity_v1",
        "distance": None if infinite else distance,
        "distance_status": "infinite" if infinite else "finite",
        "per_dimension": {
            key: None if not isfinite(value) else value
            for key, value in per_dimension.items()
        },
        "essential_class_policy": (
            "essential classes match only within the same homological dimension; "
            "unequal essential counts yield infinite distance"
        ),
        "finite_class_policy": (
            "finite points use L-infinity matching cost; diagonal cost is half persistence"
        ),
        "uncertainty": uncertainty,
        "field": "GF(2) input diagrams",
        "scientific_truth_established": False,
    }


def vietoris_rips_filtration(
    points: Sequence[Sequence[float]], *, max_edge_length: float,
    max_dimension: int | None = 2, metric: str = "euclidean",
    max_points: int | None = 32, max_simplices: int | None = 10000,
    max_pairwise_distances: int | None = 10000,
    max_candidate_simplices: int | None = 1000000,
):
    """Construct a deterministic Vietoris-Rips filtration from a finite point cloud.

    max_dimension=None requests all dimensions through n-1. An integer
    dimension is a deliberate mathematical truncation, not a resource limit.
    Resource budgets are independently configurable; exceeding one raises
    ValueError before returning a partial filtration. Set a budget to None to
    disable that particular guard (the caller then owns the resource risk).

    Vertices use input-order IDs. Each simplex enters at the maximum pairwise
    distance among its vertices. A finite edge threshold defines the requested
    filtration range; it is not a computational resource budget.
    """
    if max_dimension is not None and (
        isinstance(max_dimension, bool) or not isinstance(max_dimension, int)
        or max_dimension < 0
    ):
        raise ValueError("max_dimension must be a non-negative integer or None")
    for value, name, minimum in (
        (max_points, "max_points", 0),
        (max_simplices, "max_simplices", 1),
        (max_pairwise_distances, "max_pairwise_distances", 0),
        (max_candidate_simplices, "max_candidate_simplices", 0),
    ):
        if value is not None and (
            isinstance(value, bool) or not isinstance(value, int) or value < minimum
        ):
            raise ValueError(f"{name} must be None or an integer >= {minimum}")
    threshold = float(max_edge_length)
    if not isfinite(threshold) or threshold < 0:
        raise ValueError("max_edge_length must be finite and non-negative")
    if metric not in {"euclidean", "manhattan"}:
        raise ValueError("metric must be 'euclidean' or 'manhattan'")

    normalized_points = []
    coordinate_dimension = None
    for point in points:
        try:
            coordinates = tuple(float(value) for value in point)
        except (TypeError, ValueError):
            raise ValueError("each point must contain finite numeric coordinates")
        if not coordinates or any(not isfinite(value) for value in coordinates):
            raise ValueError("points must have non-empty finite coordinates")
        if coordinate_dimension is None:
            coordinate_dimension = len(coordinates)
        elif len(coordinates) != coordinate_dimension:
            raise ValueError("all points must have the same coordinate dimension")
        normalized_points.append(coordinates)

    count = len(normalized_points)
    if max_points is not None and count > max_points:
        raise ValueError(f"point count {count} exceeds max_points={max_points}")
    pairwise_count = count * (count - 1) // 2
    if (max_pairwise_distances is not None
            and pairwise_count > max_pairwise_distances):
        raise ValueError(
            f"pairwise distance count {pairwise_count} exceeds "
            f"max_pairwise_distances={max_pairwise_distances}"
        )

    effective_dimension = min(
        count - 1, count - 1 if max_dimension is None else max_dimension
    ) if count else -1
    candidate_count = sum(
        comb(count, size) for size in range(1, effective_dimension + 2)
    )
    if (max_candidate_simplices is not None
            and candidate_count > max_candidate_simplices):
        raise ValueError(
            f"candidate simplex count {candidate_count} exceeds "
            f"max_candidate_simplices={max_candidate_simplices}"
        )
    if max_simplices is not None and count > max_simplices:
        raise ValueError(f"vertex count {count} exceeds max_simplices={max_simplices}")

    distances = {}
    for i, j in combinations(range(count), 2):
        deltas = [abs(a - b) for a, b in zip(normalized_points[i], normalized_points[j])]
        distance = (sum(deltas) if metric == "manhattan"
                    else sum(delta * delta for delta in deltas) ** 0.5)
        distances[(i, j)] = distance

    filtered = [((str(i),), 0.0) for i in range(count)]
    for size in range(2, effective_dimension + 2):
        for indices in combinations(range(count), size):
            birth = max(distances[(i, j)] for i, j in combinations(indices, 2))
            if birth <= threshold:
                if max_simplices is not None and len(filtered) >= max_simplices:
                    raise ValueError(
                        f"simplex count would exceed max_simplices={max_simplices}"
                    )
                filtered.append((tuple(str(i) for i in indices), birth))

    filtered.sort(key=lambda item: (item[1], len(item[0]), item[0]))
    dimension_truncated = max_dimension is not None and max_dimension < count - 1
    return {
        "construction": "vietoris_rips",
        "metric": metric,
        "max_edge_length": threshold,
        "requested_max_dimension": max_dimension,
        "max_dimension": effective_dimension,
        "dimension_truncated": dimension_truncated,
        "point_count": count,
        "pairwise_distance_count": pairwise_count,
        "candidate_simplex_count": candidate_count,
        "simplex_count": len(filtered),
        "filtered_simplices": filtered,
        "resource_limits": {
            "max_points": max_points,
            "max_simplices": max_simplices,
            "max_pairwise_distances": max_pairwise_distances,
            "max_candidate_simplices": max_candidate_simplices,
        },
        "computation_complete": True,
        "method": "deterministic bounded clique enumeration",
        "scientific_truth_established": False,
    }



def analyze_persistence_stability(
    reference_report, perturbation_reports, *, target_report=None,
):
    """Summarize empirical persistence-diagram sensitivity under perturbations.

    Reports caller-generated perturbed diagrams; it does not generate perturbations
    or assume a sampling distribution. Optional target comparison tracks how the
    observed-to-target discrepancy changes across the supplied finite ensemble.
    These summaries are empirical, not probabilities or confidence intervals.
    """
    if not isinstance(perturbation_reports, (list, tuple)) or not perturbation_reports:
        raise ValueError("perturbation_reports must be a non-empty sequence of reports")
    _normalize_persistence_diagram(reference_report, "reference_report")
    if target_report is not None:
        _normalize_persistence_diagram(target_report, "target_report")
    comparisons = [compare_persistence_diagrams(reference_report, report)
                   for report in perturbation_reports]
    distances = [item["distance"] for item in comparisons]

    def summarize(values):
        finite = [value for value in values if value is not None]
        return {
            "count": len(values), "finite_count": len(finite),
            "infinite_count": len(values) - len(finite),
            "minimum": min(finite) if finite else None,
            "maximum": max(finite) if finite else None,
            "mean": sum(finite) / len(finite) if finite else None,
            "status": "finite" if len(finite) == len(values) else "contains_infinite",
        }

    result = {
        "metric": "imia_persistence_stability_v1",
        "reference_to_perturbation": summarize(distances),
        "perturbation_comparisons": comparisons,
        "ensemble_interpretation": (
            "Empirical sensitivity over the supplied perturbation reports only; "
            "no perturbation distribution, probability, confidence interval, "
            "or scientific truth is inferred."
        ),
        "scientific_truth_established": False,
    }
    if target_report is not None:
        baseline = compare_persistence_diagrams(reference_report, target_report)
        target_comparisons = [compare_persistence_diagrams(report, target_report)
                              for report in perturbation_reports]
        target_distances = [item["distance"] for item in target_comparisons]
        if baseline["distance"] is not None and all(v is not None for v in target_distances):
            shifts = [abs(v - baseline["distance"]) for v in target_distances]
            shift_summary = {
                "status": "finite", "maximum_absolute_shift": max(shifts, default=0.0),
                "mean_absolute_shift": sum(shifts) / len(shifts),
            }
        else:
            shift_summary = {
                "status": "unbounded_or_infinite_distance",
                "maximum_absolute_shift": None, "mean_absolute_shift": None,
            }
        result["observed_target_discrepancy"] = {
            "baseline": baseline, "perturbed_summary": summarize(target_distances),
            "perturbed_comparisons": target_comparisons,
            "absolute_shift_from_baseline": shift_summary,
            "interpretation": (
                "Changes quantify sensitivity of the declared observed-to-target "
                "diagram discrepancy under supplied perturbations; they do not "
                "validate the target model."
            ),
        }
    return result



def vietoris_rips_stability_bound(reference_points, perturbed_points):
    """Return the deterministic 2*epsilon bottleneck bound for paired point clouds.

    The two inputs must have the same non-zero number of points and coordinate
    dimension. Point i in one cloud is paired with point i in the other. The
    metric is Euclidean, and the theorem applies to full Vietoris-Rips
    filtrations on the common labelled vertex set (no edge-threshold or
    dimension truncation). The function computes the maximum paired
    displacement epsilon and returns the resulting 2*epsilon upper bound;
    it does not compute persistence diagrams.

    The bound follows because each pairwise distance changes by at most
    2*epsilon (reverse triangle inequality), and each simplex enters at the
    maximum of its pairwise distances. Thus the two filtration functions on
    the same finite simplex set differ in sup norm by at most 2*epsilon.
    Algebraic stability for persistence then bounds the bottleneck distance
    in every homological dimension by that amount, over the declared field.
    """
    def normalize(points, name):
        if not isinstance(points, (list, tuple)) or not points:
            raise ValueError(f"{name} must be a non-empty sequence of points")
        normalized = []
        dimension = None
        for index, point in enumerate(points):
            if not isinstance(point, (list, tuple)) or not point:
                raise ValueError(f"{name}[{index}] must have non-empty coordinates")
            try:
                coordinates = tuple(float(value) for value in point)
            except (TypeError, ValueError):
                raise ValueError(f"{name}[{index}] must contain numeric coordinates")
            if any(not isfinite(value) for value in coordinates):
                raise ValueError(f"{name}[{index}] coordinates must be finite")
            if dimension is None:
                dimension = len(coordinates)
            elif len(coordinates) != dimension:
                raise ValueError(f"{name} points must share one coordinate dimension")
            normalized.append(coordinates)
        return normalized, dimension

    left, left_dimension = normalize(reference_points, "reference_points")
    right, right_dimension = normalize(perturbed_points, "perturbed_points")
    if len(left) != len(right):
        raise ValueError("point clouds must have the same number of paired points")
    if left_dimension != right_dimension:
        raise ValueError("point clouds must have the same coordinate dimension")

    displacements = [
        sum((a - b) ** 2 for a, b in zip(point_left, point_right)) ** 0.5
        for point_left, point_right in zip(left, right)
    ]
    epsilon = max(displacements, default=0.0)
    return {
        "metric": "euclidean",
        "filtration": "full_vietoris_rips",
        "paired_point_count": len(left),
        "coordinate_dimension": left_dimension,
        "maximum_paired_displacement_epsilon": epsilon,
        "bottleneck_distance_upper_bound": 2.0 * epsilon,
        "bound_status": "theoretical",
        "assumptions": [
            "point indices define the correspondence between the two clouds",
            "both filtrations use the same labelled finite vertex set",
            "full Vietoris-Rips filtrations are used without edge-threshold truncation",
            "no homological-dimension truncation is applied",
            "Euclidean metric and identical coefficient field are used",
        ],
        "derivation": (
            "Each paired point moves by at most epsilon; reverse triangle "
            "inequality bounds every pairwise-distance change by 2*epsilon. "
            "Simplex entry times are maxima of pairwise distances, so the "
            "filtration functions differ in sup norm by at most 2*epsilon. "
            "Persistence algebraic stability gives the bottleneck bound."
        ),
        "persistence_diagrams_computed": False,
        "scientific_truth_established": False,
    }


def analyze_ordinal_annotation_agreement(annotations: Sequence[dict]):
    """Compute quadratic ordinal Krippendorff-style alpha for blinded ratings.

    Each record contains item_id, domain, annotator_id, rubric_version, and an
    integer rating from 1 through 5. Missing ratings are represented by absent
    records. Every item must have at least two distinct annotators. Agreement
    is calculated from raw independent ratings; adjudicated labels must not
    overwrite them.
    """
    if isinstance(annotations, (str, bytes)) or not isinstance(annotations, Sequence) or not annotations:
        raise ValueError("annotations must be a non-empty sequence")

    seen_pairs = set()
    item_domains = {}
    item_ratings = {}
    rubric_versions = set()
    annotators = set()
    for index, record in enumerate(annotations):
        if not isinstance(record, dict):
            raise ValueError(f"annotations[{index}] must be an object")
        item_id = record.get("item_id")
        domain = record.get("domain")
        annotator_id = record.get("annotator_id")
        rubric_version = record.get("rubric_version")
        rating = record.get("rating")
        for value, name in (
            (item_id, "item_id"), (domain, "domain"),
            (annotator_id, "annotator_id"), (rubric_version, "rubric_version"),
        ):
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"annotations[{index}] {name} must be a non-empty string")
        if isinstance(rating, bool) or not isinstance(rating, int) or not 1 <= rating <= 5:
            raise ValueError(f"annotations[{index}] rating must be an integer from 1 through 5")
        pair = (item_id, annotator_id)
        if pair in seen_pairs:
            raise ValueError(f"annotator {annotator_id} rated item {item_id} more than once")
        seen_pairs.add(pair)
        if item_id in item_domains and item_domains[item_id] != domain:
            raise ValueError(f"item {item_id} has inconsistent domain metadata")
        item_domains[item_id] = domain
        item_ratings.setdefault(item_id, []).append(rating)
        rubric_versions.add(rubric_version)
        annotators.add(annotator_id)

    if len(rubric_versions) != 1:
        raise ValueError("all annotations must use one rubric_version")
    if any(len(ratings) < 2 for ratings in item_ratings.values()):
        raise ValueError("every item must have ratings from at least two annotators")

    def summarize(records):
        ratings_by_item = {}
        annotator_ids = set()
        for record in records:
            ratings_by_item.setdefault(record["item_id"], []).append(record["rating"])
            annotator_ids.add(record["annotator_id"])
        counts = [0] * 5
        for ratings in ratings_by_item.values():
            for rating in ratings:
                counts[rating - 1] += 1
        total = sum(counts)
        observed_disagreement = 0.0
        for ratings in ratings_by_item.values():
            n = len(ratings)
            for left in ratings:
                for right in ratings:
                    if left != right:
                        observed_disagreement += ((left - right) / 4.0) ** 2 / (n - 1)
        observed_disagreement /= total
        expected_disagreement = 0.0
        if total > 1:
            for left_index, left_count in enumerate(counts, start=1):
                for right_index, right_count in enumerate(counts, start=1):
                    expected_disagreement += (
                        left_count * right_count * ((left_index - right_index) / 4.0) ** 2
                    )
            expected_disagreement /= total * (total - 1)
        alpha = (
            1.0 - observed_disagreement / expected_disagreement
            if expected_disagreement > 0 else None
        )
        return {
            "item_count": len(ratings_by_item),
            "annotation_count": total,
            "annotator_count": len(annotator_ids),
            "category_counts": {str(index + 1): count for index, count in enumerate(counts)},
            "observed_disagreement": observed_disagreement,
            "expected_disagreement": expected_disagreement,
            "alpha": alpha,
            "status": "defined" if alpha is not None else "undefined_zero_expected_disagreement",
        }

    overall = summarize(list(annotations))
    domains = {}
    for domain in sorted(set(item_domains.values())):
        domain_records = [
            record for record in annotations if item_domains[record["item_id"]] == domain
        ]
        domains[domain] = summarize(domain_records)
    return {
        "metric": "imia_quadratic_ordinal_krippendorff_alpha_v1",
        "rubric_version": next(iter(rubric_versions)),
        "ordinal_scale": {"minimum": 1, "maximum": 5},
        "distance": "squared_normalized_rank_difference",
        "overall": overall,
        "by_domain": domains,
        "interpretation": (
            "Alpha measures reproducibility of ratings under the declared ordinal "
            "distance; it is not scientific truth, label validity, or proof that "
            "the annotator panel represents all relevant expertise."
        ),
        "raw_annotations_preserved": True,
        "adjudication_replaces_raw_ratings": False,
    }
