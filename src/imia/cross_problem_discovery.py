"""Evidence-bounded comparison of reproducible IMIA experiment packages.

The engine identifies structural resemblance and exact-structure result
disagreement. It does not infer causation or scientific truth.
"""
from __future__ import annotations

from collections import defaultdict
from hashlib import sha256
import json
from itertools import combinations
from typing import Any, Mapping, Sequence

from imia.experiment_execution import verify_execution_package


def _canonical(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def _digest(value: Any) -> str:
    return sha256(_canonical(value).encode("utf-8")).hexdigest()


def _problem_from_package(package: Mapping[str, Any]) -> dict[str, Any]:
    record = package.get("experiment_record")
    if not isinstance(record, Mapping):
        raise ValueError("experiment_record missing")
    artifact = record.get("run_artifact")
    if not isinstance(artifact, Mapping) or not isinstance(artifact.get("problem"), Mapping):
        raise ValueError("recorded problem definition missing")
    return dict(artifact["problem"])


def _structure(problem: Mapping[str, Any]) -> dict[str, Any]:
    """Return a deterministic, name-preserving topology of the encoded LP/IP."""
    variables = problem.get("variables")
    objective = problem.get("objective")
    constraints = problem.get("constraints", [])
    if not isinstance(variables, Mapping) or not isinstance(objective, Mapping):
        raise ValueError("problem lacks supported variable/objective structure")
    names = sorted(variables)
    if not all(isinstance(name, str) for name in names):
        raise ValueError("variable names must be strings")
    objective_coefficients = objective.get("coefficients", {})
    if not isinstance(objective_coefficients, Mapping):
        raise ValueError("objective coefficients must be an object")
    rows = []
    if not isinstance(constraints, list):
        raise ValueError("constraints must be a list")
    for row in constraints:
        if not isinstance(row, Mapping) or not isinstance(row.get("coefficients"), Mapping):
            raise ValueError("constraint row is malformed")
        coeff = row["coefficients"]
        rows.append({
            "sense": row.get("sense"),
            "coefficients": [coeff.get(name, 0) for name in names],
            "rhs": row.get("rhs"),
        })
    rows.sort(key=_canonical)
    return {
        "variable_count": len(names),
        "variables": [{"name": n, "min": variables[n].get("min"),
                       "max": variables[n].get("max")} for n in names],
        "objective_sense": objective.get("sense"),
        "objective_coefficients": [objective_coefficients.get(n, 0) for n in names],
        "constraints": rows,
    }


def _features(structure: Mapping[str, Any]) -> set[str]:
    """Coarse features for discovery ranking, not an equivalence proof."""
    result = {
        f"variables:{structure['variable_count']}",
        f"objective_sense:{structure['objective_sense']}",
        f"constraint_count:{len(structure['constraints'])}",
    }
    result.update(f"constraint_sense:{r['sense']}" for r in structure["constraints"])
    result.update(f"bound_width:{v['max'] - v['min']}"
                  for v in structure["variables"])
    return result


def analyze_cross_problem_packages(
    packages: Sequence[Mapping[str, Any]],
) -> dict[str, Any]:
    """Compare only packages that pass integrity checking and deterministic replay.

    Structural resemblance is ranked by a coarse feature Jaccard score.
    Contradictions are flagged only for identical normalized problem structures
    with different recorded outcomes. Every generated hypothesis is PROPOSED.
    """
    if not isinstance(packages, Sequence) or isinstance(packages, (str, bytes)):
        raise ValueError("packages must be a sequence of execution packages")

    accepted = []
    rejected = []
    seen = set()
    for index, package in enumerate(packages):
        if not isinstance(package, Mapping):
            rejected.append({"index": index, "reason": "package is not an object"})
            continue
        package_id = package.get("execution_digest")
        if not isinstance(package_id, str) or not package_id:
            rejected.append({"index": index, "reason": "execution digest missing"})
            continue
        if package_id in seen:
            rejected.append({"index": index, "reason": "duplicate execution package"})
            continue
        seen.add(package_id)
        check = verify_execution_package(package)
        if not check.get("valid") or not check.get("reproduced"):
            rejected.append({"index": index, "reason": "integrity or replay validation failed",
                             "validation_errors": check.get("errors", [])})
            continue
        try:
            problem = _problem_from_package(package)
            structure = _structure(problem)
        except (TypeError, ValueError) as exc:
            rejected.append({"index": index, "reason": str(exc)})
            continue
        observed = package.get("observed")
        if not isinstance(observed, Mapping):
            rejected.append({"index": index, "reason": "observed result missing"})
            continue
        accepted.append({
            "package_id": package_id,
            "gap_id": package.get("gap_id"),
            "problem_id": problem.get("problem_id"),
            "structure": structure,
            "structure_digest": _digest(structure),
            "features": _features(structure),
            "observed": dict(observed),
        })

    pairs = []
    exact_groups: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for item in accepted:
        exact_groups[item["structure_digest"]].append(item)

    for left, right in combinations(accepted, 2):
        union = left["features"] | right["features"]
        similarity = (len(left["features"] & right["features"]) / len(union)) if union else 1.0
        exact = left["structure_digest"] == right["structure_digest"]
        pair = {
            "left_package": left["package_id"],
            "right_package": right["package_id"],
            "feature_similarity": round(similarity, 6),
            "identical_encoded_structure": exact,
            "relationship": "EXACT_STRUCTURE" if exact else
                            "STRUCTURAL_RESEMBLANCE" if similarity >= 0.5 else "WEAK_RESEMBLANCE",
            "interpretation": "Similarity is descriptive; it does not establish shared causation.",
        }
        if exact:
            a, b = left["observed"], right["observed"]
            differing = [field for field in ("candidate_status", "objective_value", "assignment")
                         if a.get(field) != b.get(field)]
            if differing:
                pair["contradiction_candidate"] = {
                    "status": "REQUIRES_REVIEW",
                    "differing_result_fields": differing,
                    "interpretation": (
                        "Identical encoded inputs produced different recorded outputs; "
                        "investigate execution versions, environment, determinism, and record integrity."
                    ),
                }
        pairs.append(pair)

    recurring = [
        {"structure_digest": digest, "package_ids": [x["package_id"] for x in group],
         "count": len(group)}
        for digest, group in exact_groups.items() if len(group) > 1
    ]
    hypotheses = []
    for pair in pairs:
        if pair["relationship"] in {"EXACT_STRUCTURE", "STRUCTURAL_RESEMBLANCE"}:
            hypotheses.append({
                "id": "CPD-" + _digest([pair["left_package"], pair["right_package"]])[:12],
                "kind": "CROSS_PROBLEM_STRUCTURE_COMPARISON",
                "status": "PROPOSED",
                "package_ids": [pair["left_package"], pair["right_package"]],
                "question": (
                    "Does the shared encoded structure correspond to a reusable "
                    "mathematical pattern across these problem contexts?"
                ),
                "required_next_steps": [
                    "expert review of problem encodings",
                    "domain-specific interpretation",
                    "independent test on a preregistered held-out problem",
                ],
                "scientific_acceptance": "NOT_EVALUATED",
            })

    return {
        "schema": "imia.cross-problem-discovery/1.0",
        "summary": {
            "submitted": len(packages),
            "validated": len(accepted),
            "rejected": len(rejected),
            "pairwise_comparisons": len(pairs),
            "recurring_exact_structures": len(recurring),
            "proposed_hypotheses": len(hypotheses),
        },
        "validated_packages": [
            {"package_id": x["package_id"], "gap_id": x["gap_id"],
             "problem_id": x["problem_id"], "structure_digest": x["structure_digest"]}
            for x in accepted
        ],
        "rejected_packages": rejected,
        "pairwise_relationships": pairs,
        "recurring_structures": recurring,
        "contradiction_candidates": [
            {"left_package": p["left_package"], "right_package": p["right_package"],
             **p["contradiction_candidate"]}
            for p in pairs if "contradiction_candidate" in p
        ],
        "hypotheses": hypotheses,
        "governance": {
            "scientific_acceptance": "NOT_EVALUATED",
            "causal_claims_made": False,
            "human_expert_review_required": True,
            "scope": "bounded integer optimization packages with deterministic replay",
        },
    }
