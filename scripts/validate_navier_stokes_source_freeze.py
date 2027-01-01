"""Validate the Navier-Stokes WP-00 source-freeze record.

This checks manifest structure and fail-closed status labels only. It does not
fetch source bytes, verify Git objects, build Lean, or validate mathematics.
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any

_SHA40 = re.compile(r"^[0-9a-f]{40}$")
_REQUIRED_FILES = {
    "README.md",
    "formalization.yaml",
    "lean-toolchain",
    "lakefile.toml",
    "lake-manifest.json",
    "NavierStokes/ComparatorDefinitions.lean",
    "NavierStokes/ComparatorSolution.lean",
    "NavierStokes/ComparatorR3Theorem.lean",
    "NavierStokes/ComparatorTheorem.lean",
    "ComparatorChallenges/NavierStokes.json",
    "ComparatorChallenges/NavierStokes.lean",
}
_REQUIRED_DECLARATIONS = {
    ("C", "NavierStokes.Comparator.navier_stokes_breakdown_R3"),
    ("D", "NavierStokes.Comparator.navier_stokes_breakdown_periodic"),
}


def validate_manifest(data: Any) -> list[str]:
    """Return all structural or assurance-boundary violations."""
    errors: list[str] = []
    if not isinstance(data, dict):
        return ["manifest must be a JSON object"]

    for field in ("schema_version", "campaign_id", "source_repository"):
        if not isinstance(data.get(field), str) or not data[field].strip():
            errors.append(f"{field} must be a non-empty string")

    for field in ("source_commit", "source_tree"):
        value = data.get(field)
        if not isinstance(value, str) or not _SHA40.fullmatch(value):
            errors.append(f"{field} must be a 40-character lowercase Git SHA")

    files = data.get("source_files")
    if not isinstance(files, list):
        errors.append("source_files must be a list")
        files = []
    seen: set[str] = set()
    for item in files:
        if not isinstance(item, dict):
            errors.append("each source_files entry must be an object")
            continue
        path = item.get("path")
        blob = item.get("git_blob_sha1")
        if not isinstance(path, str) or not path:
            errors.append("source file path must be a non-empty string")
        elif path in seen:
            errors.append(f"duplicate source file path: {path}")
        else:
            seen.add(path)
        if not isinstance(blob, str) or not _SHA40.fullmatch(blob):
            errors.append(f"invalid Git blob SHA for {path!r}")
    missing = sorted(_REQUIRED_FILES - seen)
    if missing:
        errors.append("missing required frozen files: " + ", ".join(missing))

    toolchain = data.get("toolchain")
    if not isinstance(toolchain, dict):
        errors.append("toolchain must be an object")
    else:
        if toolchain.get("build_status") != "NOT_RUN_BY_IMIA":
            errors.append("build_status must remain NOT_RUN_BY_IMIA until reproduced")
        if toolchain.get("comparator_status") != "NOT_RUN_BY_IMIA":
            errors.append("comparator_status must remain NOT_RUN_BY_IMIA until reproduced")

    formal = data.get("formalization_metadata")
    if not isinstance(formal, dict):
        errors.append("formalization_metadata must be an object")
    else:
        declarations = formal.get("declarations")
        found: set[tuple[str, str]] = set()
        if not isinstance(declarations, list):
            errors.append("formalization declarations must be a list")
        else:
            for declaration in declarations:
                if isinstance(declaration, dict):
                    found.add((declaration.get("alternative"), declaration.get("declaration")))
        missing_declarations = sorted(_REQUIRED_DECLARATIONS - found)
        if missing_declarations:
            errors.append(f"missing C/D declarations: {missing_declarations}")

    scope = data.get("clay_scope")
    if not isinstance(scope, dict):
        errors.append("clay_scope must be an object")
    else:
        if scope.get("alternatives_in_scope") != ["C", "D"]:
            errors.append("this WP-00 campaign must be scoped to alternatives C and D")
        if scope.get("alternatives_not_established_by_this_campaign") != ["A", "B"]:
            errors.append("unforced alternatives A and B must remain explicitly out of scope")
        if scope.get("forced_breakdown_is_not_unforced_blowup") is not True:
            errors.append("forced/unforced distinction must be explicit")

    assurance = data.get("assurance")
    if not isinstance(assurance, dict):
        errors.append("assurance must be an object")
    else:
        if assurance.get("tect_x_decision") != "BLOCKED":
            errors.append("TECT-X must remain BLOCKED until its evidence gates are met")
        if assurance.get("claim_state") not in {"PROPOSED", "UNDER REVIEW"}:
            errors.append("claim_state cannot exceed PROPOSED/UNDER REVIEW at WP-00")
        for field in ("statement_equivalence", "independent_lean_build",
                      "comparator_reproduction", "pde_estimate_audit",
                      "independent_expert_review"):
            if assurance.get(field) != "NOT RUN" and assurance.get(field) != "NOT REVIEWED":
                errors.append(f"{field} must remain explicitly incomplete at WP-00")

    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    args = parser.parse_args()
    try:
        data = json.loads(args.manifest.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        parser.error(str(exc))
    errors = validate_manifest(data)
    if errors:
        for error in errors:
            print(f"ERROR: {error}")
        return 1
    print("WP-00 manifest structure valid; scientific and build assurance remain unverified.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
