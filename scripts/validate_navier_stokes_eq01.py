"""Validate the EQ-01 derivative-equivalence audit specification.

This checks dimensions, norm-comparison constants, and conservative assurance
labels. It does not prove the inequalities or establish Lean/Clay equivalence.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

_EXPECTED_DIMS = {"initial_velocity": 3, "forcing": 4}
_REQUIRED_LEMMAS = {"EQ01-L1", "EQ01-L2", "EQ01-L3", "EQ01-L4", "EQ01-L5"}


def validate_eq01(data: Any) -> list[str]:
    errors: list[str] = []
    if not isinstance(data, dict):
        return ["EQ-01 audit must be a JSON object"]
    if data.get("campaign_id") != "IMIA-NS-EQ01":
        errors.append("campaign_id must identify IMIA-NS-EQ01")
    if data.get("status") != "AUDIT_SPECIFIED_PROOF_OPEN":
        errors.append("EQ-01 must remain audit-specified with proof open")

    spaces = data.get("spaces")
    if not isinstance(spaces, dict):
        errors.append("spaces must be an object")
        spaces = {}
    for name, dimension in _EXPECTED_DIMS.items():
        item = spaces.get(name)
        if not isinstance(item, dict):
            errors.append(f"missing space specification: {name}")
            continue
        if item.get("domain_dimension") != dimension:
            errors.append(f"{name} domain dimension must be {dimension}")
        if item.get("codomain_dimension") != 3:
            errors.append(f"{name} codomain dimension must be 3")

    comparison = data.get("finite_dimensional_norm_comparison")
    if not isinstance(comparison, dict):
        errors.append("finite_dimensional_norm_comparison must be an object")
    else:
        op_to_coord = comparison.get("operator_to_coordinate", {})
        coord_to_op = comparison.get("coordinate_to_operator", {})
        if op_to_coord.get("constant") != "1":
            errors.append("operator-to-coordinate constant must remain 1")
        if coord_to_op.get("constant") != "d^(m/2)":
            errors.append("coordinate-to-operator constant must remain d^(m/2)")
        if coord_to_op.get("dimension_initial_velocity") != 3:
            errors.append("initial-velocity norm comparison must use dimension 3")
        if coord_to_op.get("dimension_forcing") != 4:
            errors.append("forcing norm comparison must use product dimension 4")
        if comparison.get("uniform_decay_exponent", "").find("No uniformity in m") < 0:
            errors.append("must explicitly avoid claiming a decay constant uniform in derivative order m")

    boundary = data.get("boundary_domain_obligation")
    if not isinstance(boundary, dict) or boundary.get("status") != "OPEN":
        errors.append("closed-half-space derivative obligation must remain OPEN")
    elif "Do not silently replace" not in boundary.get("prohibited_inference", ""):
        errors.append("must prohibit silently replacing within-derivatives at the boundary")

    obligations = data.get("proof_obligations")
    if not isinstance(obligations, list):
        errors.append("proof_obligations must be a list")
    else:
        ids = {item.get("id") for item in obligations if isinstance(item, dict)}
        missing = sorted(_REQUIRED_LEMMAS - ids)
        if missing:
            errors.append("missing EQ-01 proof obligations: " + ", ".join(missing))

    assurance = data.get("assurance")
    if not isinstance(assurance, dict):
        errors.append("assurance must be an object")
    else:
        # Source-level progress may be recorded without promoting it to
        # verified formal evidence. Keep the allowed intermediate states narrow.
        allowed_lean_states = {
            "NOT_RUN",
            "PARTIAL_SOURCE_ADDED_BUILD_PENDING",
            "PARTIAL_SOURCE_ADDED_BUILD_PASSED",
        }
        if assurance.get("lean_proofs") not in allowed_lean_states:
            errors.append(
                "assurance.lean_proofs must remain NOT_RUN or "
                "a partial source/build state until all obligations are discharged"
            )
        allowed_eq01_states = {
            "OPEN",
            "PARTIAL_FORMALIZATION_BUILD_PENDING",
            "PARTIAL_FORMALIZATION_BUILD_PASSED",
        }
        if assurance.get("eq01_status") not in allowed_eq01_states:
            errors.append(
                "assurance.eq01_status must remain OPEN or "
                "a partial formalization/build state until all obligations are discharged"
            )
        expected = {
            "independent_mathematical_review": "NOT_RUN",
            "tect_x_decision": "BLOCKED",
            "wp01_equivalence": "NOT_ESTABLISHED",
            "theorem_acceptance": "NOT_ACCEPTED",
        }
        for key, value in expected.items():
            if assurance.get(key) != value:
                errors.append(f"assurance.{key} must remain {value}")
        if assurance.get("eq01_status") in {"PARTIAL_FORMALIZATION_BUILD_PENDING", "PARTIAL_FORMALIZATION_BUILD_PASSED"}:
            obligations_by_id = {
                item.get("id"): item
                for item in data.get("proof_obligations", [])
                if isinstance(item, dict)
            }
            if obligations_by_id.get("EQ01-L1", {}).get("status") not in {
                "LEAN_SOURCE_ADDED_BUILD_PENDING",
                "LEAN_SOURCE_ADDED_BUILD_PASSED",
            }:
                errors.append(
                    "partial EQ-01 status requires EQ01-L1 source/build evidence"
                )

    scope = data.get("scope_boundary")
    if not isinstance(scope, dict) or scope.get("alternatives") != ["C", "D"] or scope.get("not_established") != ["A", "B"]:
        errors.append("EQ-01 scope must retain C/D and explicitly exclude A/B")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("audit", type=Path)
    args = parser.parse_args()
    try:
        data = json.loads(args.audit.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        parser.error(str(exc))
    errors = validate_eq01(data)
    if errors:
        for error in errors:
            print(f"ERROR: {error}")
        return 1
    print("EQ-01 audit specification valid; derivative equivalence remains unproved.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
