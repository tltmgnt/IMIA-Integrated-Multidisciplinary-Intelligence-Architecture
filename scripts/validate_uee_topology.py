#!/usr/bin/env python3
"""Build and validate the IMIA UEE topology/gap report.

This tool reconciles existing authoritative inventories. It does not create
canonical IDs, infer semantic mappings, execute event handlers, or promote
coverage/evidence/claims. A valid report is an inventory integrity result only.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Any

TGA_DIMENSIONS = [
    "structural", "functional", "temporal", "dependency", "constraint",
    "causal", "evidence", "recovery", "governance", "learning",
]
LIFECYCLE_DIMENSIONS = [
    "detection", "classification", "handling", "evidence_persistence",
    "recovery", "governance",
]
COVERAGE_STATES = {
    "NOT_IMPLEMENTED", "NOT_TESTED", "PASS", "FAIL", "BLOCKED", "NOT_APPLICABLE",
}
TGA_STATES = {"UNKNOWN", "PRESENT", "ABSENT", "MITIGATED", "NOT_APPLICABLE"}
SCENARIO_STATUSES = {
    "SPECIFIED", "IMPLEMENTED", "TESTED", "INDEPENDENTLY_REPRODUCED", "ACCEPTED",
}
MODULE_STATUSES = {"NOT_IMPLEMENTED", "DESIGN_ONLY", "IMPLEMENTED", "TESTED",
                   "INDEPENDENTLY_REPRODUCED", "ACCEPTED"}


def _load(path: Path, errors: list[str]) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        errors.append(f"{path}: cannot load JSON: {exc}")
        return None


def _is_nonempty(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def build_topology(root: Path) -> tuple[dict[str, Any], list[str]]:
    errors: list[str] = []
    base = root / "research/p-vs-np/eventuality"
    catalog = _load(base / "EVENTUALITY_CATALOG.json", errors)
    registry = _load(base / "UNIVERSAL_EVENTUALITY_REGISTRY.json", errors)
    matrix = _load(root / "docs/UEE_EVENTUALITY_MATRIX_V1.json", errors)
    curriculum = _load(root / "curriculum/imia_omega_uee_36w.json", errors)
    if errors:
        return {}, errors

    # Canonical E001-E160 inventory: preserve exact identity and order.
    canonical_ids = [f"E{i:03d}" for i in range(1, 161)]
    catalog_events = catalog.get("events") if isinstance(catalog, dict) else None
    if not isinstance(catalog_events, list):
        errors.append("canonical catalog events must be a list")
        catalog_events = []
    source_ids = [x.get("event_id") if isinstance(x, dict) else None for x in catalog_events]
    if catalog.get("event_count") != 160 or source_ids != canonical_ids:
        errors.append("canonical catalog must contain ordered unique E001-E160 (160 rows)")

    # Registry is authoritative for mapping/coverage; this tool only checks
    # consistency and summarizes current statuses.
    registry_events = registry.get("events") if isinstance(registry, dict) else None
    if not isinstance(registry_events, list):
        errors.append("universal registry events must be a list")
        registry_events = []
    registry_ids = [x.get("event_id") if isinstance(x, dict) else None for x in registry_events]
    if registry.get("catalog_event_count") != 160 or registry_ids != canonical_ids:
        errors.append("universal registry must contain ordered E001-E160 (160 rows)")
    if registry.get("tga_dimensions") != TGA_DIMENSIONS:
        errors.append("registry TGA dimension vector differs from canonical ten dimensions")
    if registry.get("coverage_dimensions") != LIFECYCLE_DIMENSIONS:
        errors.append("registry lifecycle vector differs from canonical six dimensions")

    tga_status_counts: Counter[str] = Counter()
    tga_cell_counts: dict[str, Counter[str]] = {d: Counter() for d in TGA_DIMENSIONS}
    lifecycle_counts: dict[str, Counter[str]] = {d: Counter() for d in LIFECYCLE_DIMENSIONS}
    mapping_counts: Counter[str] = Counter()
    for row in registry_events:
        if not isinstance(row, dict):
            errors.append("registry contains a non-object event row")
            continue
        event_id = row.get("event_id", "<unknown>")
        mapping = row.get("mapping_status")
        mapping_counts[str(mapping)] += 1
        assessment = row.get("tga_assessment")
        if not isinstance(assessment, dict):
            errors.append(f"{event_id}: missing TGA assessment object")
            assessment = {}
        dimensions = assessment.get("dimensions")
        if not isinstance(dimensions, list):
            errors.append(f"{event_id}: TGA dimensions must be a list")
            dimensions = []
        observed = [d.get("dimension") if isinstance(d, dict) else None for d in dimensions]
        if observed != TGA_DIMENSIONS:
            errors.append(f"{event_id}: TGA dimensions missing, duplicated, or out of order")
        tga_status_counts[str(assessment.get("status"))] += 1
        for item in dimensions:
            if not isinstance(item, dict):
                continue
            dim, state = item.get("dimension"), item.get("gap_status")
            if dim in tga_cell_counts:
                if state not in TGA_STATES:
                    errors.append(f"{event_id}: invalid TGA state {state!r} for {dim}")
                tga_cell_counts[dim][str(state)] += 1
        coverage = row.get("coverage")
        if not isinstance(coverage, dict) or set(coverage) != set(LIFECYCLE_DIMENSIONS):
            errors.append(f"{event_id}: lifecycle coverage must contain exactly six dimensions")
            coverage = coverage if isinstance(coverage, dict) else {}
        for dim in LIFECYCLE_DIMENSIONS:
            state = coverage.get(dim)
            if state not in COVERAGE_STATES:
                errors.append(f"{event_id}: invalid lifecycle state {state!r} for {dim}")
            lifecycle_counts[dim][str(state)] += 1
        if mapping == "VERIFIED" and any(coverage.get(d) != "PASS" for d in LIFECYCLE_DIMENSIONS):
            errors.append(f"{event_id}: VERIFIED mapping lacks six-dimensional PASS")

    # Operational scenario inventory is separate from canonical event IDs.
    scenarios = matrix.get("scenarios") if isinstance(matrix, dict) else None
    if not isinstance(scenarios, list):
        errors.append("operational scenario matrix scenarios must be a list")
        scenarios = []
    scenario_ids = [x.get("id") if isinstance(x, dict) else None for x in scenarios]
    if matrix.get("scenario_count") != 140 or len(scenarios) != 140:
        errors.append("operational scenario inventory must contain exactly 140 rows")
    if len(set(scenario_ids)) != len(scenario_ids):
        errors.append("operational scenario IDs must be unique")
    if any(not isinstance(x, str) or not re.fullmatch(r"(?:[A-L](?:0[1-9]|10)|X(?:0[1-9]|1[0-9]|20))", x)
           for x in scenario_ids):
        errors.append("operational scenario ID is outside A01-L10 / X01-X20 namespace")
    if set(canonical_ids) & set(scenario_ids):
        errors.append("canonical and operational scenario namespaces overlap")
    scenario_status_counts = Counter(
        str(x.get("status")) for x in scenarios if isinstance(x, dict)
    )
    for row in scenarios:
        if not isinstance(row, dict):
            continue
        if row.get("status") not in SCENARIO_STATUSES:
            errors.append(f"{row.get('id')}: invalid operational scenario status")
        refs = row.get("evidence_refs")
        if not isinstance(refs, list) or any(not _is_nonempty(v) for v in refs):
            errors.append(f"{row.get('id')}: evidence_refs must be an array of non-empty strings")
        elif row.get("status") != "SPECIFIED" and not refs:
            errors.append(f"{row.get('id')}: status advanced without evidence_refs")

    domains = matrix.get("domains") if isinstance(matrix, dict) else None
    indexed: list[str] = []
    if not isinstance(domains, list):
        errors.append("operational scenario domains must be a list")
        domains = []
    for domain in domains:
        if not isinstance(domain, dict) or not isinstance(domain.get("scenario_ids"), list):
            errors.append("operational scenario domain entry malformed")
            continue
        indexed.extend(domain["scenario_ids"])
        domain_id = domain.get("id")
        for sid in domain["scenario_ids"]:
            match = next((x for x in scenarios if isinstance(x, dict) and x.get("id") == sid), None)
            if match is None or match.get("domain") != domain_id:
                errors.append(f"scenario {sid!r} indexed under wrong or unknown domain")
    if len(indexed) != len(set(indexed)) or set(indexed) != set(scenario_ids):
        errors.append("domain index must include each operational scenario exactly once")

    # Curriculum integrity: validate structure, not learner competency.
    milestones = curriculum.get("milestones") if isinstance(curriculum, dict) else None
    if not isinstance(milestones, list):
        errors.append("curriculum milestones must be a list")
        milestones = []
    if curriculum.get("milestone_count") != 12 or len(milestones) != 12:
        errors.append("curriculum must define exactly 12 milestones")
    module_rows = []
    milestone_ids = []
    for milestone in milestones:
        if not isinstance(milestone, dict):
            errors.append("curriculum contains malformed milestone")
            continue
        milestone_ids.append(milestone.get("id"))
        modules = milestone.get("modules")
        if not isinstance(modules, list) or len(modules) != 4:
            errors.append(f"{milestone.get('id')}: each milestone must define four modules")
            continue
        module_rows.extend(modules)
    expected_modules = {f"M{m}.{n}" for m in range(1, 13) for n in range(1, 5)}
    actual_modules = [x.get("module_id") for x in module_rows if isinstance(x, dict)]
    if set(milestone_ids) != {f"M{i}" for i in range(1, 13)} or len(set(milestone_ids)) != 12:
        errors.append("curriculum milestone IDs must be M1-M12 exactly once")
    if len(actual_modules) != 48 or set(actual_modules) != expected_modules or len(set(actual_modules)) != 48:
        errors.append("curriculum modules must be M1.1-M12.4 exactly once")
    module_status_counts: Counter[str] = Counter()
    for module in module_rows:
        if not isinstance(module, dict):
            errors.append("curriculum contains malformed module")
            continue
        status = module.get("status")
        if status not in MODULE_STATUSES:
            errors.append(f"{module.get('module_id')}: invalid module status")
        module_status_counts[str(status)] += 1
        if status in {"TESTED", "INDEPENDENTLY_REPRODUCED", "ACCEPTED"}:
            errors.append(f"{module.get('module_id')}: curriculum status promotion requires an evidence-gated assessment record")
    scoring = curriculum.get("scoring")
    if not isinstance(scoring, list) or sum(
        x.get("weight", 0) for x in scoring if isinstance(x, dict)
    ) != 100:
        errors.append("curriculum scoring weights must total 100")

    verified = sum(1 for row in registry_events if isinstance(row, dict) and row.get("mapping_status") == "VERIFIED")
    lifecycle_pass_cells = sum(
        counts["PASS"] for counts in lifecycle_counts.values()
    )
    tga_assessed = tga_status_counts["ASSESSED"]
    report = {
        "report_schema": "imia.omega.uee.topology-report.v1",
        "assurance_disposition": "BLOCKED" if errors or verified != 160 or lifecycle_pass_cells != 960 or tga_assessed != 160 else "ELIGIBLE_FOR_GOVERNANCE_REVIEW",
        "scope": {
            "canonical_events": 160,
            "operational_scenarios": 140,
            "combined_inventory_rows": len(canonical_ids) + len(scenarios),
            "tga_dimensions_per_event": 10,
            "potential_tga_cells": 1600,
            "lifecycle_dimensions_per_event": 6,
            "potential_lifecycle_cells": 960,
            "curriculum_milestones": len(milestones),
            "curriculum_modules": len(module_rows),
        },
        "mapping_status_counts": dict(sorted(mapping_counts.items())),
        "tga_assessment_status_counts": dict(sorted(tga_status_counts.items())),
        "tga_gap_status_counts_by_dimension": {
            dim: dict(sorted(counts.items())) for dim, counts in tga_cell_counts.items()
        },
        "lifecycle_status_counts_by_dimension": {
            dim: dict(sorted(counts.items())) for dim, counts in lifecycle_counts.items()
        },
        "operational_scenario_status_counts": dict(sorted(scenario_status_counts.items())),
        "curriculum_module_status_counts": dict(sorted(module_status_counts.items())),
        "verified_event_mappings": verified,
        "lifecycle_pass_cells": lifecycle_pass_cells,
        "tga_assessed_events": tga_assessed,
        "errors": errors,
        "limitations": [
            "Inventory integrity is not runtime event coverage.",
            "TGA cell counts are diagnostics, not proof of causal or structural completeness.",
            "The 300-row combined inventory is bounded, not exhaustive.",
            "No semantic mapping is inferred between canonical events and operational scenarios.",
            "No evidence, competency, or scientific claim is promoted by this report.",
        ],
    }
    return report, errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd(), help="repository root")
    parser.add_argument("--report", type=Path, help="optional JSON report output path")
    args = parser.parse_args()
    report, errors = build_topology(args.root.resolve())
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    if errors:
        for error in errors:
            print(f"ERROR: {error}", file=sys.stderr)
        print(f"BLOCKED: {len(errors)} topology integrity error(s)", file=sys.stderr)
        return 1
    print(json.dumps({
        "assurance_disposition": report["assurance_disposition"],
        "scope": report["scope"],
        "verified_event_mappings": report["verified_event_mappings"],
        "lifecycle_pass_cells": report["lifecycle_pass_cells"],
        "tga_assessed_events": report["tga_assessed_events"],
        "errors": 0,
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
