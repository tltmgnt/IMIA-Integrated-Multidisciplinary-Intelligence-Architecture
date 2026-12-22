"""Six-problem Millennium statement review registry.

The registry joins dated CMI status snapshots and available public claim-intake
records to a common scope-comparison workflow. It intentionally does not invent
mathematical transcriptions: all scope fields start empty until source-reviewed.
"""
from __future__ import annotations

from copy import deepcopy
from typing import Any, Mapping

from imia.millennium_claim_intake import list_claim_intakes
from imia.millennium_claim_status import STATUS_AS_OF, list_status_records
from imia.millennium_scope_comparator import (
    SCOPE_FIELDS,
    compare_millennium_statement_scopes,
)

SCHEMA = "imia.millennium.six-problem-review.v1"

# IDs are stable internal identifiers. Sources are the Clay problem pages from
# the dated status registry; the page contents must still be transcribed/reviewed.
_CLAIM_BY_PROBLEM = {
    "riemann-hypothesis": "claim-riemann-2026-11-20",
    "navier-stokes": "claim-navier-stokes-2026-09-08-openai",
    "birch-swinnerton-dyer": "claim-bsd-2026-12-19-openai",
}


def _empty_scope() -> dict[str, None]:
    return {field: None for field in SCOPE_FIELDS}


def build_millennium_review_registry(
    scope_inputs: Mapping[str, Mapping[str, Mapping[str, Any]]] | None = None,
) -> dict[str, Any]:
    """Build all six review records; optionally compare supplied transcriptions.

    scope_inputs maps problem_id to {official, manuscript, lean}. Each source
    mapping must use the comparator's exact required field vocabulary.
    Missing scope inputs are explicitly INCOMPLETE, never inferred from prose.
    """
    supplied = scope_inputs or {}
    known_ids = {item["problem_id"] for item in list_status_records()}
    unknown = sorted(set(supplied) - known_ids)
    if unknown:
        raise ValueError(f"unknown Millennium problem IDs: {unknown}")

    intake_by_problem = {
        item["problem_id"]: item for item in list_claim_intakes()
    }
    records: list[dict[str, Any]] = []
    for status in list_status_records():
        problem_id = str(status["problem_id"])
        claim = intake_by_problem.get(problem_id)
        raw = supplied.get(problem_id)
        if raw is None:
            scopes = {
                "official": _empty_scope(),
                "manuscript": _empty_scope(),
                "lean": _empty_scope(),
            }
            comparison = compare_millennium_statement_scopes(**scopes)
            transcription_state = "NOT_TRANSCRIBED"
        else:
            if set(raw) != {"official", "manuscript", "lean"}:
                raise ValueError(
                    f"{problem_id} must supply exactly official, manuscript, and lean scopes"
                )
            scopes = {
                name: dict(raw[name])
                for name in ("official", "manuscript", "lean")
            }
            comparison = compare_millennium_statement_scopes(**scopes)
            transcription_state = "RESEARCHER_SUPPLIED_UNVERIFIED"
        records.append({
            "problem_id": problem_id,
            "official_problem_source_urls": list(status["source_urls"]),
            "cmi_status_as_of": STATUS_AS_OF,
            "cmi_page_label": status["cmi_page_label"],
            "public_announcement": status["public_announcement"],
            "claim_id": claim["claim_id"] if claim else None,
            "claim_intake_state": {
                "artifact_state": claim["artifact_state"],
                "independent_review_state": claim["independent_review_state"],
                "reproduction_state": claim["reproduction_state"],
                "cmi_prize_acceptance": claim["cmi_prize_acceptance"],
            } if claim else None,
            "transcription_state": transcription_state,
            "scopes": scopes,
            "comparison": comparison,
            "outstanding_items": [
                f"{source}.{field}"
                for source, values in scopes.items()
                for field in SCOPE_FIELDS
                if not isinstance(values.get(field), str)
                or not values[field].strip()
            ],
            "solution_claim": False,
        })

    return {
        "schema": SCHEMA,
        "status_as_of": STATUS_AS_OF,
        "problem_count": len(records),
        "records": records,
        "summary": _summarize(records),
        "safeguards": [
            "No official, manuscript, or Lean mathematical transcription is fabricated.",
            "CMI status is a dated snapshot and is not an independent proof assessment.",
            "Textual scope comparison does not establish semantic equivalence or proof validity.",
            "No record can be promoted to a Millennium solution by this registry.",
        ],
    }


def _summarize(records: list[dict[str, Any]]) -> dict[str, Any]:
    counts = {"MISMATCH": 0, "INCOMPLETE": 0, "STRUCTURALLY_ALIGNED": 0}
    for record in records:
        counts[record["comparison"]["structural_status"]] += 1
    return {
        "structural_status_counts": counts,
        "problems_with_claim_intake": sum(
            record["claim_id"] is not None for record in records
        ),
        "problems_without_claim_intake": [
            record["problem_id"] for record in records if record["claim_id"] is None
        ],
        "problems_with_unresolved_scope_fields": [
            record["problem_id"] for record in records if record["outstanding_items"]
        ],
        "all_solution_claims_false": all(
            record["solution_claim"] is False for record in records
        ),
    }


def validate_millennium_review_registry(registry: Mapping[str, Any]) -> list[str]:
    """Validate six-problem coverage and conservative review-state invariants."""
    errors: list[str] = []
    if registry.get("schema") != SCHEMA:
        errors.append("unsupported registry schema")
    records = registry.get("records")
    if not isinstance(records, list):
        return errors + ["records must be a list"]
    expected = {item["problem_id"] for item in list_status_records()}
    actual = [item.get("problem_id") for item in records]
    if len(actual) != len(set(actual)):
        errors.append("duplicate problem_id")
    if set(actual) != expected:
        errors.append("registry must contain exactly the six Millennium problems")
    for record in records:
        if record.get("solution_claim") is not False:
            errors.append(f"{record.get('problem_id')}: solution_claim must remain false")
        comparison = record.get("comparison", {})
        for field in (
            "semantic_equivalence",
            "proof_validity",
            "millennium_problem_resolution",
        ):
            if comparison.get(field) != "NOT_ASSESSED":
                errors.append(f"{record.get('problem_id')}: {field} must remain NOT_ASSESSED")
        if record.get("transcription_state") == "NOT_TRANSCRIBED":
            if comparison.get("structural_status") != "INCOMPLETE":
                errors.append(f"{record.get('problem_id')}: untranscribed scope must be INCOMPLETE")
    return errors


def millennium_review_report(
    scope_inputs: Mapping[str, Mapping[str, Mapping[str, Any]]] | None = None,
) -> dict[str, Any]:
    """Return a compact problem-by-problem report with explicit missing work."""
    registry = build_millennium_review_registry(scope_inputs)
    return {
        "schema": "imia.millennium.review-report.v1",
        "status_as_of": registry["status_as_of"],
        "summary": deepcopy(registry["summary"]),
        "problems": [
            {
                "problem_id": item["problem_id"],
                "claim_id": item["claim_id"],
                "transcription_state": item["transcription_state"],
                "structural_status": item["comparison"]["structural_status"],
                "outstanding_item_count": len(item["outstanding_items"]),
                "outstanding_items": list(item["outstanding_items"]),
                "scope_mismatches": {
                    f"{pair['left']}_vs_{pair['right']}": pair["mismatched_fields"]
                    for pair in item["comparison"]["comparisons"]
                    if pair["mismatched_fields"]
                },
                "solution_claim": False,
            }
            for item in registry["records"]
        ],
        "limitations": list(registry["safeguards"]),
    }
