"""Validate the WP-01 Clay-to-Lean alignment record.

This validates traceability and conservative status labels, not mathematical
equivalence or the correctness of either proof.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

_REQUIRED_OBLIGATIONS = {"EQ-01", "EQ-02", "EQ-03", "EQ-04", "EQ-05", "EQ-06"}
_EXPECTED_DECLARATIONS = {
    "C": "NavierStokes.Comparator.navier_stokes_breakdown_R3",
    "D": "NavierStokes.Comparator.navier_stokes_breakdown_periodic",
}


def validate_alignment(data: Any) -> list[str]:
    errors: list[str] = []
    if not isinstance(data, dict):
        return ["alignment must be a JSON object"]
    if data.get("campaign_id") != "IMIA-NS-WP01":
        errors.append("campaign_id must identify IMIA-NS-WP01")
    if data.get("status") != "PRELIMINARY_MAPPING_WITH_OPEN_SEMANTIC_OBLIGATIONS":
        errors.append("WP-01 must remain preliminary until equivalence obligations close")

    clay = data.get("authoritative_clay_source")
    if (not isinstance(clay, dict) or clay.get("page") != 2
            or not isinstance(clay.get("url"), str)
            or not clay["url"].endswith("navierstokes.pdf")):
        errors.append("official Clay statement reference and page 2 are required")

    frozen = data.get("frozen_formalization")
    if not isinstance(frozen, dict):
        errors.append("frozen_formalization must be an object")
    else:
        commit = frozen.get("commit")
        if not isinstance(commit, str) or len(commit) != 40:
            errors.append("formalization commit must be a full Git SHA")
        for key in ("challenge_reference", "submitted_definition_dependency", "submitted_theorem_file"):
            item = frozen.get(key)
            if not isinstance(item, dict) or not item.get("path"):
                errors.append(f"{key} must include its exact source path")
            elif not isinstance(item.get("blob_sha1"), str) or len(item["blob_sha1"]) != 40:
                errors.append(f"{key} must include a full Git blob SHA")

    alternatives = data.get("alternatives")
    if not isinstance(alternatives, dict):
        errors.append("alternatives C and D must be recorded")
        alternatives = {}
    for key, declaration in _EXPECTED_DECLARATIONS.items():
        item = alternatives.get(key)
        if not isinstance(item, dict):
            errors.append(f"alternative {key} must be an object")
            continue
        if item.get("lean_declaration") != declaration:
            errors.append(f"alternative {key} declaration does not match the frozen theorem name")
        if not item.get("clay_equations"):
            errors.append(f"alternative {key} must cite its Clay equation set")
        if not item.get("initial_data_type") or not item.get("force_type") or not item.get("excluded_solution_type"):
            errors.append(f"alternative {key} must map data, force, and excluded solution classes")
        if item.get("assessment") != "STRUCTURAL_MATCH; coordinate-derivative and PDE-operator equivalence still require explicit audit.":
            errors.append(f"alternative {key} must preserve the qualified structural-match status")

    obligations = data.get("equivalence_obligations")
    if not isinstance(obligations, list):
        errors.append("equivalence_obligations must be a list")
    else:
        ids = {item.get("id") for item in obligations if isinstance(item, dict)}
        missing = sorted(_REQUIRED_OBLIGATIONS - ids)
        if missing:
            errors.append("missing equivalence obligations: " + ", ".join(missing))

    assurance = data.get("assurance")
    if not isinstance(assurance, dict):
        errors.append("assurance must be an object")
    else:
        if assurance.get("tect_x_decision") != "BLOCKED":
            errors.append("TECT-X must remain BLOCKED")
        if assurance.get("theorem_acceptance") != "NOT_ACCEPTED":
            errors.append("theorem must remain NOT_ACCEPTED")
        if assurance.get("wp01") != "MAPPING_RECORDED_NOT_PROVED":
            errors.append("WP-01 must not be promoted to a proof or equivalence acceptance")

    scope = data.get("scope_boundary")
    if not isinstance(scope, dict) or scope.get("established_by_this_mapping") != ["C", "D"] or scope.get("not_established") != ["A", "B"]:
        errors.append("C/D scope and A/B non-claims must remain explicit")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("alignment", type=Path)
    args = parser.parse_args()
    try:
        data = json.loads(args.alignment.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        parser.error(str(exc))
    errors = validate_alignment(data)
    if errors:
        for error in errors:
            print(f"ERROR: {error}")
        return 1
    print("WP-01 alignment record valid; mathematical equivalence remains unverified.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
