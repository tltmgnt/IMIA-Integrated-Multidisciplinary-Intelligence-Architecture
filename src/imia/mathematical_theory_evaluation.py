"""Prediction testing and revision proposals for synthesized candidate theories.

Observational agreement is evidence only. Revisions are proposed artifacts and
never silently replace a theory or promote a mathematical claim.
"""
from __future__ import annotations
from hashlib import sha256
import json
from typing import Any, Mapping, Sequence

def _digest(value: Any) -> str:
    return sha256(json.dumps(value, sort_keys=True, separators=(",", ":"),
                             ensure_ascii=False, allow_nan=False).encode()).hexdigest()

def _holds(relation: Mapping[str, Any], assignment: Mapping[str, int]) -> bool:
    coeffs = relation.get("coefficients")
    if not isinstance(coeffs, Mapping) or not coeffs or not set(coeffs).issubset(assignment):
        raise ValueError("prediction assignment is missing relation variables")
    if any(type(v) is not int for v in coeffs.values()) or type(relation.get("rhs")) is not int:
        raise ValueError("relation coefficients and rhs must be integers")
    if any(type(assignment[k]) is not int for k in coeffs):
        raise ValueError("assignment values must be integers")
    lhs = sum(coeffs[k] * assignment[k] for k in coeffs)
    rhs, sense = relation["rhs"], relation.get("sense")
    operations = {"==": lhs == rhs, "!=": lhs != rhs, "<=": lhs <= rhs,
                  ">=": lhs >= rhs, "<": lhs < rhs, ">": lhs > rhs}
    if sense not in operations:
        raise ValueError("unsupported relation sense")
    return operations[sense]

def generate_discriminating_cases(theories: Sequence[Mapping[str, Any]],
                                  assignments: Sequence[Mapping[str, int]]) -> dict[str, Any]:
    """Find supplied assignments on which candidate theories disagree."""
    if not theories:
        raise ValueError("at least one candidate theory is required")
    rows = []
    for index, assignment in enumerate(assignments):
        predictions = {}
        for theory in theories:
            tid = theory.get("theory_id")
            if not isinstance(tid, str) or not tid:
                raise ValueError("each theory requires a theory_id")
            checks = []
            for relation in theory.get("relations", []):
                rel = relation.get("relation", relation)
                if set(rel.get("coefficients", {})).issubset(assignment):
                    checks.append(_holds(rel, assignment))
            predictions[tid] = tuple(checks)
        distinct = len({json.dumps(v) for v in predictions.values()}) > 1
        if distinct:
            rows.append({"case_id": f"discriminator-{index:04d}",
                         "assignment": dict(assignment), "predictions": predictions,
                         "distinguishes_theories": True})
    result = {"schema": "imia.theory-discriminators/1.0",
              "candidate_case_count": len(assignments), "discriminating_case_count": len(rows),
              "cases": rows, "interpretation": "Only supplied assignments were evaluated."}
    result["discriminator_sha256"] = _digest(result)
    return result

def evaluate_theory_predictions(synthesis: Mapping[str, Any], *,
                                observations: Sequence[Mapping[str, Any]],
                                revision_candidates: Sequence[Mapping[str, Any]] = ()) -> dict[str, Any]:
    """Compare candidate theory predictions with supplied observed outcomes."""
    if synthesis.get("schema") != "imia.candidate-theory-synthesis/1.0":
        raise ValueError("unsupported theory synthesis")
    body = {k:v for k,v in synthesis.items() if k != "synthesis_sha256"}
    if synthesis.get("synthesis_sha256") != _digest(body):
        raise ValueError("theory synthesis digest mismatch")
    evaluations = []
    for theory in synthesis.get("theories", []):
        relation_by_id = {x["candidate_id"]: x["relation"] for x in theory.get("relations", [])}
        checks = []
        for index, observation in enumerate(observations):
            assignment = observation.get("assignment")
            observed = observation.get("observed")
            if not isinstance(assignment, Mapping) or not isinstance(observed, Mapping):
                raise ValueError("each observation requires assignment and observed mappings")
            for candidate_id, outcome in observed.items():
                if candidate_id not in relation_by_id:
                    continue
                if type(outcome) is not bool:
                    raise ValueError("observed outcomes must be booleans")
                predicted = _holds(relation_by_id[candidate_id], assignment)
                checks.append({"observation_id": observation.get("observation_id", str(index)),
                               "candidate_id": candidate_id, "predicted": predicted,
                               "observed": outcome, "matches": predicted == outcome})
        mismatches = [x for x in checks if not x["matches"]]
        failed_ids = sorted({x["candidate_id"] for x in mismatches})
        proposals = []
        for candidate in revision_candidates:
            if candidate.get("theory_id") != theory.get("theory_id"):
                continue
            if not isinstance(candidate.get("relations"), list):
                raise ValueError("revision candidate requires a relations list")
            proposals.append({"revision_id": candidate.get("revision_id"),
                              "relations": candidate["relations"],
                              "rationale": candidate.get("rationale", ""),
                              "status": "PROPOSED_REVISION_ONLY"})
        evaluations.append({"theory_id": theory["theory_id"], "checks": checks,
                            "observation_count": len(checks),
                            "match_count": len(checks) - len(mismatches),
                            "mismatch_count": len(mismatches),
                            "falsified_candidate_ids_on_supplied_observations": failed_ids,
                            "revision_proposals": proposals,
                            "status": "OBSERVATIONAL_MISMATCH" if mismatches else
                                      ("NO_OBSERVATIONS" if not checks else "MATCHED_SUPPLIED_OBSERVATIONS")})
    result = {"schema": "imia.theory-evaluation/1.0",
              "source_synthesis_sha256": synthesis["synthesis_sha256"],
              "status": "EVALUATED" if evaluations else "NO_THEORIES_TO_EVALUATE",
              "evaluations": evaluations,
              "governance": {"observations_are_proof": False,
                             "revision_proposals_auto_applied": False,
                             "automatic_claim_promotion": False,
                             "human_review_required": True},
              "limitations": ["Evaluation is limited to caller-supplied observations.",
                              "A mismatch challenges only the encoded relation and supplied case.",
                              "Agreement does not establish universal validity or causal explanation."]}
    result["evaluation_sha256"] = _digest(result)
    return result
