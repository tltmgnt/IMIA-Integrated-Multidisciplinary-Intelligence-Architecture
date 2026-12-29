"""Evidence-bounded six-dimensional coverage reporting for the IMIA registry.

This module reports registry dispositions; it does not execute handlers, verify
artifacts, authorize TECT-X transitions, or promote scientific claims.
"""
from __future__ import annotations

from collections import Counter
from typing import Any

EVENT_IDS = tuple(f"E{i:03d}" for i in range(1, 161))
COVERAGE_DIMENSIONS = (
    "detection",
    "classification",
    "handling",
    "evidence_persistence",
    "recovery",
    "governance",
)
COVERAGE_STATUSES = (
    "NOT_IMPLEMENTED",
    "NOT_TESTED",
    "PASS",
    "FAIL",
    "BLOCKED",
    "NOT_APPLICABLE",
)
DISPLAY_STATUSES = (
    "PASS",
    "NOT_IMPLEMENTED",
    "NOT_TESTED",
    "FAIL",
    "BLOCKED",
    "NOT_APPLICABLE",
)
MAPPING_STATUSES = ("UNMAPPED", "PARTIALLY_MAPPED", "MAPPED", "VERIFIED")


def build_coverage_report(registry: dict[str, Any]) -> dict[str, Any]:
    """Validate registry identity/coverage shape and return deterministic counts."""
    if registry.get("registry_id") != "imia.omega.universal_eventuality_registry":
        raise ValueError("unexpected registry_id")
    events = registry.get("events")
    if not isinstance(events, list) or len(events) != len(EVENT_IDS):
        raise ValueError("registry must contain exactly 160 events")
    actual_ids = [row.get("event_id") if isinstance(row, dict) else None for row in events]
    if actual_ids != list(EVENT_IDS):
        raise ValueError("registry event IDs must be unique, ordered E001..E160")

    dimensions: dict[str, Any] = {}
    fully_passing: list[str] = []
    events_with_gaps: set[str] = set()
    for dimension in COVERAGE_DIMENSIONS:
        counts: Counter[str] = Counter()
        gaps: dict[str, list[str]] = {status: [] for status in COVERAGE_STATUSES if status != "PASS"}
        for row in events:
            coverage = row.get("coverage")
            if not isinstance(coverage, dict):
                raise ValueError(f"{row['event_id']}: missing coverage object")
            status = coverage.get(dimension)
            if status not in COVERAGE_STATUSES:
                raise ValueError(f"{row['event_id']}: invalid {dimension} status {status!r}")
            counts[status] += 1
            if status != "PASS":
                gaps[status].append(row["event_id"])
                events_with_gaps.add(row["event_id"])
        dimensions[dimension] = {
            "denominator": len(EVENT_IDS),
            "counts": {status: counts.get(status, 0) for status in COVERAGE_STATUSES},
            "pass_count": counts.get("PASS", 0),
            "non_pass_event_ids": gaps,
        }

    for row in events:
        coverage = row["coverage"]
        if all(coverage[dimension] == "PASS" for dimension in COVERAGE_DIMENSIONS):
            fully_passing.append(row["event_id"])

    mapping_counts = Counter(row.get("mapping_status") for row in events)
    invalid_mappings = sorted(set(mapping_counts) - set(MAPPING_STATUSES))
    if invalid_mappings:
        raise ValueError(f"invalid mapping statuses: {invalid_mappings}")

    # Coverage is evidence-bearing state, not a free-form dashboard label.
    # Reject impossible promotion combinations before calculating aggregates.
    for row in events:
        event_id = row["event_id"]
        mapping = row.get("mapping_status")
        coverage = row["coverage"]
        has_pass = any(coverage[dimension] == "PASS" for dimension in COVERAGE_DIMENSIONS)
        if mapping in {"UNMAPPED", "PARTIALLY_MAPPED"} and has_pass:
            raise ValueError(f"{event_id}: {mapping} cannot claim coverage PASS")
        if mapping in {"MAPPED", "VERIFIED"}:
            required_refs = ("source_component", "transition_guard_ref", "rust_handler_ref", "test_refs")
            if not all(row.get(key) for key in required_refs):
                raise ValueError(f"{event_id}: {mapping} requires source, guard, handler and test references")
        if has_pass and (
            not row.get("test_refs")
            or not isinstance(row.get("tested_commit"), str)
            or len(row["tested_commit"]) != 40
            or any(char not in "0123456789abcdefABCDEF" for char in row["tested_commit"])
        ):
            raise ValueError(f"{event_id}: PASS coverage requires test references and exact commit SHA")
        if mapping == "VERIFIED" and not all(
            coverage[dimension] == "PASS" for dimension in COVERAGE_DIMENSIONS
        ):
            raise ValueError(f"{event_id}: VERIFIED mapping requires all six dimensions PASS")

    total_cells = len(EVENT_IDS) * len(COVERAGE_DIMENSIONS)
    pass_cells = sum(item["pass_count"] for item in dimensions.values())
    return {
        "report_schema": "imia.universal_eventuality_coverage_report.v1",
        "registry_id": registry["registry_id"],
        "registry_version": registry.get("registry_version"),
        "event_count": len(EVENT_IDS),
        "coverage_dimensions": list(COVERAGE_DIMENSIONS),
        "coverage_cells": total_cells,
        "pass_cells": pass_cells,
        "pass_fraction": pass_cells / total_cells,
        "fully_passing_event_count": len(fully_passing),
        "fully_passing_event_ids": fully_passing,
        "events_with_at_least_one_non_pass_dimension": len(events_with_gaps),
        "mapping_status_counts": {
            status: mapping_counts.get(status, 0) for status in MAPPING_STATUSES
        },
        "dimensions": dimensions,
        "interpretation": (
            "PASS is a recorded registry disposition only. This report does not "
            "independently verify runtime behavior, evidence authenticity, recovery, "
            "formal refinement, or TECT-X authorization. NOT_APPLICABLE is not PASS."
        ),
    }


def render_markdown(report: dict[str, Any]) -> str:
    """Render a compact, deterministic Markdown report."""
    lines = [
        "# IMIA Universal Eventuality Coverage",
        "",
        f"- Registry: {report['registry_id']} ({report.get('registry_version')})",
        f"- Canonical events: {report['event_count']}",
        f"- Coverage cells: {report['pass_cells']}/{report['coverage_cells']} PASS",
        f"- Events with all six dimensions PASS: {report['fully_passing_event_count']}/{report['event_count']}",
        f"- Events with at least one non-PASS dimension: {report['events_with_at_least_one_non_pass_dimension']}",
        "",
        "| Dimension | " + " | ".join(DISPLAY_STATUSES) + " |",
        "|---|" + "---:|" * len(DISPLAY_STATUSES),
    ]
    for dimension in report["coverage_dimensions"]:
        counts = report["dimensions"][dimension]["counts"]
        lines.append("| " + dimension + " | " + " | ".join(
            str(counts[status]) for status in DISPLAY_STATUSES
        ) + " |")
    lines.extend(
        [
            "",
            "## Mapping status",
            "",
            "| Status | Events |",
            "|---|---:|",
        ]
    )
    for status, count in report["mapping_status_counts"].items():
        lines.append(f"| {status} | {count} |")
    lines.extend(["", f"> {report['interpretation']}", ""])
    return "\n".join(lines)
