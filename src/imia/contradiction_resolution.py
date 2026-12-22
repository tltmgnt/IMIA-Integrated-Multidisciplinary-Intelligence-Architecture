"""Structured triage and competing-test design for scientific contradictions.

This module turns reviewed contradiction candidates into explicit diagnostic
alternatives. It does not choose a winning theory or infer a root cause.
"""
from __future__ import annotations

from hashlib import sha256
import json
from typing import Any, Mapping, Sequence


CATEGORIES = (
    "DATA_OR_PROVENANCE_ERROR",
    "MODEL_OR_ENCODING_ERROR",
    "EXECUTION_OR_ENVIRONMENT_ERROR",
    "MEASUREMENT_OR_OBSERVATION_ERROR",
    "GENUINE_THEORETICAL_DISAGREEMENT",
)

DIAGNOSTICS = {
    "DATA_OR_PROVENANCE_ERROR": {
        "signals": ("source_record_mismatch", "missing_provenance", "input_version_mismatch"),
        "question": "Were the compared inputs and source records actually identical and traceable?",
        "test": "Reconstruct both input datasets from immutable source records and compare canonical hashes.",
    },
    "MODEL_OR_ENCODING_ERROR": {
        "signals": ("model_version_mismatch", "encoding_mismatch", "assumption_mismatch"),
        "question": "Did the two runs encode the same formal problem and assumptions?",
        "test": "Independently translate the source problem into the formal model and compare constraints, units, and assumptions.",
    },
    "EXECUTION_OR_ENVIRONMENT_ERROR": {
        "signals": ("software_version_mismatch", "solver_configuration_mismatch",
                    "environment_mismatch", "nondeterminism_suspected"),
        "question": "Can execution or environment differences explain the result divergence?",
        "test": "Replay both records in a pinned, clean environment with recorded software and configuration.",
    },
    "MEASUREMENT_OR_OBSERVATION_ERROR": {
        "signals": ("measurement_calibration_issue", "measurement_protocol_mismatch",
                    "observation_record_mismatch"),
        "question": "Were outputs measured and recorded using comparable validated procedures?",
        "test": "Repeat measurement with calibrated instrumentation and a blinded, preregistered protocol.",
    },
    "GENUINE_THEORETICAL_DISAGREEMENT": {
        "signals": ("prior_diagnostics_excluded", "independent_replication_conflict"),
        "question": "Do independently replicated results remain inconsistent after data, model, execution, and measurement checks?",
        "test": "Design a preregistered experiment whose predicted outcomes differ between the competing explanations.",
    },
}


def _canonical(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def _stable_id(value: Any) -> str:
    return sha256(_canonical(value).encode("utf-8")).hexdigest()[:16]


def _validate_candidate(candidate: Mapping[str, Any], index: int) -> dict[str, Any]:
    if not isinstance(candidate, Mapping):
        raise ValueError(f"candidate {index} must be an object")
    left = candidate.get("left_package")
    right = candidate.get("right_package")
    status = candidate.get("status")
    fields = candidate.get("differing_result_fields")
    if not all(isinstance(x, str) and x.strip() for x in (left, right)):
        raise ValueError(f"candidate {index} requires two package identifiers")
    if left == right:
        raise ValueError(f"candidate {index} must reference distinct packages")
    if status not in {"REQUIRES_REVIEW", "CONFIRMED_BY_REVIEW"}:
        raise ValueError(f"candidate {index} is not an eligible contradiction candidate")
    if not isinstance(fields, list) or not fields or any(
        x not in {"candidate_status", "objective_value", "assignment"} for x in fields
    ):
        raise ValueError(f"candidate {index} has unsupported differing result fields")
    return {"left_package": left, "right_package": right,
            "status": status, "differing_result_fields": sorted(set(fields))}


def resolve_contradiction_candidates(
    candidates: Sequence[Mapping[str, Any]],
    *,
    diagnostic_observations: Mapping[str, Sequence[str]] | None = None,
) -> dict[str, Any]:
    """Generate competing explanations and discriminating tests.

    diagnostic_observations maps a stable contradiction ID to explicitly supplied
    signal names. Signals are observations supplied by a reviewer, not inferred
    from the result mismatch. With no signals, all five explanations remain open.
    """
    if not isinstance(candidates, Sequence) or isinstance(candidates, (str, bytes)):
        raise ValueError("candidates must be a sequence")
    if diagnostic_observations is not None and not isinstance(diagnostic_observations, Mapping):
        raise ValueError("diagnostic_observations must be an object")

    cases = []
    seen = set()
    for index, raw in enumerate(candidates):
        candidate = _validate_candidate(raw, index)
        case_id = "CR-" + _stable_id(candidate)
        if case_id in seen:
            continue
        seen.add(case_id)
        supplied = (diagnostic_observations or {}).get(case_id, ())
        if not isinstance(supplied, Sequence) or isinstance(supplied, (str, bytes)):
            raise ValueError(f"diagnostics for {case_id} must be a sequence")
        if any(not isinstance(signal, str) for signal in supplied):
            raise ValueError(f"diagnostics for {case_id} must be strings")
        known_signals = {s for spec in DIAGNOSTICS.values() for s in spec["signals"]}
        unknown = sorted(set(supplied) - known_signals)
        if unknown:
            raise ValueError(f"unknown diagnostic signals for {case_id}: {unknown}")

        explanations = []
        for category, spec in DIAGNOSTICS.items():
            matched = sorted(set(supplied) & set(spec["signals"]))
            explanations.append({
                "category": category,
                "status": "SIGNAL_OBSERVED" if matched else "OPEN_ALTERNATIVE",
                "observed_signals": matched,
                "hypothesis": spec["question"],
                "discriminating_test": spec["test"],
                "winner_selected": False,
            })

        cases.append({
            "contradiction_id": case_id,
            **candidate,
            "diagnostic_signals": sorted(set(supplied)),
            "competing_explanations": explanations,
            "resolution_state": "UNRESOLVED",
            "recommended_sequence": [
                "verify source data and provenance",
                "audit model encoding and assumptions",
                "pin software, solver settings, and execution environment",
                "audit measurement and observation protocol where applicable",
                "only then test genuine theoretical disagreement with a preregistered discriminating experiment",
            ],
            "theory_competition": {
                "status": "NOT_RUN",
                "required": [
                    "at least two explicit competing hypotheses",
                    "distinct prospective predictions",
                    "preregistered discriminating experiment",
                    "independent reproduction",
                    "adversarial review",
                ],
            },
        })

    return {
        "schema": "imia.contradiction-resolution/1.0",
        "summary": {
            "submitted": len(candidates),
            "unique_cases": len(cases),
            "unresolved": len(cases),
            "hypothesis_alternatives": sum(len(c["competing_explanations"]) for c in cases),
        },
        "cases": cases,
        "governance": {
            "root_cause_inferred": False,
            "winning_theory_selected": False,
            "scientific_acceptance": "NOT_EVALUATED",
            "human_review_required": True,
            "state_transition_authorized": False,
        },
    }
