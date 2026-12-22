"""Conservative structural comparison of official, manuscript, and Lean scopes.

This module detects explicit field-level differences and omissions. It does not
parse mathematics, prove semantic equivalence, or decide whether a result solves
a Millennium Prize Problem. Every result leaves semantic review unassessed.
"""
from __future__ import annotations

import re
from collections.abc import Mapping
from typing import Any

SCOPE_FIELDS = (
    "domain", "hypotheses", "quantifiers", "conclusion",
    "initial_conditions", "boundary_conditions", "forcing_conditions",
    "regularity_assumptions",
)


def _normalize(value: str) -> str:
    """Fold whitespace only; preserve mathematical symbols and wording."""
    return re.sub(r"\\s+", " ", value).strip()


def _validate_scope(name: str, scope: Mapping[str, Any]) -> None:
    if not isinstance(scope, Mapping):
        raise TypeError(f"{name} scope must be a mapping")
    for field, value in scope.items():
        if field not in SCOPE_FIELDS:
            raise ValueError(f"unknown {name} scope field: {field}")
        if value is not None and not isinstance(value, str):
            raise TypeError(f"{name}.{field} must be a string or None")


def _compare_pair(left_name: str, left: Mapping[str, Any], right_name: str, right: Mapping[str, Any]) -> dict[str, Any]:
    missing: list[str] = []
    mismatches: list[str] = []
    matches: list[str] = []
    details: dict[str, dict[str, str]] = {}
    for field in SCOPE_FIELDS:
        left_value, right_value = left.get(field), right.get(field)
        left_missing = not isinstance(left_value, str) or not left_value.strip()
        right_missing = not isinstance(right_value, str) or not right_value.strip()
        if left_missing:
            missing.append(f"{left_name}.{field}")
        if right_missing:
            missing.append(f"{right_name}.{field}")
        if left_missing or right_missing:
            continue
        if _normalize(left_value) == _normalize(right_value):
            matches.append(field)
        else:
            mismatches.append(field)
            details[field] = {left_name: left_value, right_name: right_value}
    # A known contradiction is more informative than incompleteness elsewhere.
    # This precedence is mirrored by the aggregate report status.
    status = "MISMATCH" if mismatches else (
        "INCOMPLETE" if missing else "STRUCTURALLY_ALIGNED"
    )
    return {
        "left": left_name, "right": right_name, "status": status,
        "matched_fields": matches, "mismatched_fields": mismatches,
        "missing_fields": sorted(set(missing)), "mismatch_details": details,
    }


def compare_millennium_statement_scopes(
    official: Mapping[str, Any], manuscript: Mapping[str, Any], lean: Mapping[str, Any]
) -> dict[str, Any]:
    """Compare required scope fields across official, written, and Lean claims.

    Inputs are researcher-curated transcriptions. Exact text is compared after
    whitespace folding; mathematical meaning and logical implication are not
    interpreted.
    """
    scopes = {"official": official, "manuscript": manuscript, "lean": lean}
    for name, scope in scopes.items():
        _validate_scope(name, scope)
    comparisons = [
        _compare_pair("official", official, "manuscript", manuscript),
        _compare_pair("manuscript", manuscript, "lean", lean),
        _compare_pair("official", official, "lean", lean),
    ]
    statuses = {item["status"] for item in comparisons}
    overall = "MISMATCH" if "MISMATCH" in statuses else (
        "INCOMPLETE" if "INCOMPLETE" in statuses else "STRUCTURALLY_ALIGNED"
    )
    return {
        "schema": "imia.millennium.scope-comparison.v1",
        "structural_status": overall,
        "semantic_equivalence": "NOT_ASSESSED",
        "proof_validity": "NOT_ASSESSED",
        "millennium_problem_resolution": "NOT_ASSESSED",
        "comparisons": comparisons,
        "scope_fields": list(SCOPE_FIELDS),
        "limitations": [
            "Inputs are manually transcribed; source authenticity and transcription accuracy are not checked.",
            "Whitespace-folded text equality is not mathematical semantic equivalence.",
            "No theorem proving, Lean execution, proof dependency audit, or independent review occurs.",
            "Structural alignment must not promote a claim to supported or solved.",
        ],
    }
