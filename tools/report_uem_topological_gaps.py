#!/usr/bin/env python3
"""Report UEM topology and evidence gaps without inferring semantic coverage."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
TAXONOMY_PATH = ROOT / "docs/assurance/UEM_100_DOMAIN_TAXONOMY.json"
CROSSWALK_PATH = ROOT / "docs/assurance/UEM_100_DOMAIN_CROSSWALK.json"
SCENARIO_PATH = ROOT / "docs/UEE_EVENTUALITY_MATRIX_V1.json"
CANONICAL_PATH = ROOT / "research/p-vs-np/eventuality/EVENTUALITY_CATALOG.json"
TGA_DIMENSIONS = (
    "structural", "functional", "temporal", "dependency", "constraint",
    "causal", "evidence", "recovery", "governance", "learning",
)


def _require_list(value: Any, name: str) -> list[dict[str, Any]]:
    if not isinstance(value, list) or any(not isinstance(item, dict) for item in value):
        raise ValueError(f"{name} must be a list of objects")
    return value


def build_uem_gap_report(
    taxonomy: dict[str, Any],
    crosswalk: dict[str, Any],
    scenarios: dict[str, Any],
    canonical_catalog: dict[str, Any],
) -> dict[str, Any]:
    """Build a deterministic report from the four authoritative source inventories.

    Only explicitly recorded crosswalk mappings create graph edges. Proposed and
    approved mappings are counted separately. No label matching or inference occurs.
    """
    if not all(isinstance(item, dict) for item in (taxonomy, crosswalk, scenarios, canonical_catalog)):
        raise ValueError("all source inventories must be JSON objects")
    domains = _require_list(taxonomy.get("domains"), "taxonomy.domains")
    crosswalk_domains = _require_list(crosswalk.get("domains"), "crosswalk.domains")
    scenario_rows = _require_list(scenarios.get("scenarios"), "scenarios.scenarios")
    canonical_rows = _require_list(canonical_catalog.get("events"), "canonical_catalog.events")

    taxonomy_ids = [row.get("id") for row in domains]
    if any(not isinstance(item, str) or not item for item in taxonomy_ids):
        raise ValueError("taxonomy domain IDs must be non-empty strings")
    if len(taxonomy_ids) != len(set(taxonomy_ids)):
        raise ValueError("taxonomy domain IDs must be unique")
    if crosswalk.get("domain_count") != len(domains) or len(crosswalk_domains) != len(domains):
        raise ValueError("crosswalk must contain exactly one row per taxonomy domain")
    if [row.get("taxonomy_domain_id") for row in crosswalk_domains] != taxonomy_ids:
        raise ValueError("crosswalk domain identities and order must match taxonomy")

    scenario_ids = {row.get("id") for row in scenario_rows}
    event_ids = {row.get("event_id") for row in canonical_rows}
    if None in scenario_ids or None in event_ids:
        raise ValueError("source inventory contains a row without an identity")
    if len(scenario_ids) != len(scenario_rows) or len(event_ids) != len(canonical_rows):
        raise ValueError("source inventory identities must be unique")

    domain_reports: list[dict[str, Any]] = []
    mapping_counts = {"UNMAPPED": 0, "PROPOSED": 0, "PARTIALLY_MAPPED": 0, "MAPPED": 0}
    approved_link_count = 0
    proposed_link_count = 0
    mapped_domain_count = 0
    for domain, row in zip(domains, crosswalk_domains):
        domain_id = domain["id"]
        mappings = row.get("mappings")
        if not isinstance(mappings, list) or any(not isinstance(item, dict) for item in mappings):
            raise ValueError(f"{domain_id}: mappings must be a list of objects")
        approved = 0
        proposed = 0
        refs: list[dict[str, str]] = []
        seen_targets: set[tuple[str, str]] = set()
        for mapping in mappings:
            kind = mapping.get("target_kind")
            target_id = mapping.get("target_id")
            status = mapping.get("status")
            if kind not in {"operational_scenario", "canonical_event"}:
                raise ValueError(f"{domain_id}: invalid target_kind {kind!r}")
            valid_targets = scenario_ids if kind == "operational_scenario" else event_ids
            if not isinstance(target_id, str) or target_id not in valid_targets:
                raise ValueError(f"{domain_id}: unknown {kind} target {target_id!r}")
            if status not in {"PROPOSED", "APPROVED", "REJECTED"}:
                raise ValueError(f"{domain_id}: invalid mapping status {status!r}")
            target = (kind, target_id)
            if target in seen_targets:
                raise ValueError(f"{domain_id}: duplicate mapping target {target!r}")
            seen_targets.add(target)
            if status == "APPROVED":
                approved += 1
                approved_link_count += 1
            elif status == "PROPOSED":
                proposed += 1
                proposed_link_count += 1
            refs.append({"target_kind": kind, "target_id": target_id, "status": status})

        status = row.get("mapping_status")
        if status not in {"UNMAPPED", "PROPOSED", "PARTIALLY_MAPPED", "MAPPED"}:
            raise ValueError(f"{domain_id}: invalid mapping_status {status!r}")
        expected_status = (
            "UNMAPPED" if not mappings else
            "MAPPED" if approved == len(mappings) and approved else
            "PARTIALLY_MAPPED" if approved else "PROPOSED"
        )
        if status != expected_status:
            raise ValueError(f"{domain_id}: mapping_status {status!r} != derived {expected_status!r}")
        mapping_counts[status] += 1
        if approved:
            mapped_domain_count += 1

        domain_reports.append({
            "domain_id": domain_id,
            "family": domain.get("family"),
            "name": domain.get("name"),
            "mapping_status": status,
            "approved_mapping_count": approved,
            "proposed_mapping_count": proposed,
            "mappings": refs,
            "tga_dimensions": {dimension: "NOT_ASSESSED" for dimension in TGA_DIMENSIONS},
            "open_tga_dimensions": list(TGA_DIMENSIONS),
            "assurance_note": (
                "A reviewed mapping establishes a taxonomy relationship only; it does not "
                "establish implementation, test coverage, independent reproduction, or acceptance."
            ),
        })

    if crosswalk.get("mapped_domain_count") != mapped_domain_count:
        raise ValueError("crosswalk.mapped_domain_count does not match approved mappings")

    connected_domains = mapped_domain_count
    return {
        "report_schema": "imia.omega.uem_topological_gap_report.v1",
        "authority": "READ_ONLY_DERIVED_REPORT",
        "source_inventory_counts": {
            "taxonomy_domains": len(domains),
            "operational_scenarios": len(scenario_rows),
            "canonical_events": len(canonical_rows),
        },
        "topology": {
            "domain_nodes": len(domains),
            "operational_scenario_nodes": len(scenario_rows),
            "canonical_event_nodes": len(canonical_rows),
            "approved_edges": approved_link_count,
            "proposed_edges": proposed_link_count,
            "domains_with_approved_edges": connected_domains,
            "domains_without_approved_edges": len(domains) - connected_domains,
            "approved_domain_connectivity_fraction": (
                connected_domains / len(domains) if domains else 0.0
            ),
        },
        "mapping_status_counts": mapping_counts,
        "tga_dimensions": {
            dimension: {
                "status": "NOT_ASSESSED",
                "domain_denominator": len(domains),
                "assessed_domains": 0,
                "open_domains": len(domains),
            }
            for dimension in TGA_DIMENSIONS
        },
        "domain_reports": domain_reports,
        "interpretation": (
            "This is a read-only topology and mapping-gap report. It does not infer mappings, "
            "execute handlers, validate runtime mitigations, authenticate evidence, or authorize "
            "TECT-X transitions. NOT_ASSESSED is not PASS. Proposed mappings are not approved."
        ),
    }


def render_markdown(report: dict[str, Any]) -> str:
    """Render a stable human-readable report."""
    counts = report["mapping_status_counts"]
    topology = report["topology"]
    lines = [
        "# IMIA Ω∞ — UEM Topological Gap Report",
        "",
        f"- Domains: {report['source_inventory_counts']['taxonomy_domains']}",
        f"- Operational scenarios: {report['source_inventory_counts']['operational_scenarios']}",
        f"- Canonical events: {report['source_inventory_counts']['canonical_events']}",
        f"- Approved mapping edges: {topology['approved_edges']}",
        f"- Proposed mapping edges: {topology['proposed_edges']}",
        f"- Domains without approved edges: {topology['domains_without_approved_edges']}",
        "",
        "| Mapping status | Domains |",
        "|---|---:|",
    ]
    for status, count in counts.items():
        lines.append(f"| {status} | {count} |")
    lines.extend([
        "",
        "## TGA-Ω dimensions",
        "",
        "| Dimension | Status | Assessed | Open |",
        "|---|---|---:|---:|",
    ])
    for dimension, item in report["tga_dimensions"].items():
        lines.append(
            f"| {dimension} | {item['status']} | {item['assessed_domains']} | {item['open_domains']} |"
        )
    lines.extend([
        "",
        "## Domain-level mapping gaps",
        "",
        "| Domain | Family | Name | Mapping status | Approved | Proposed |",
        "|---|---|---|---|---:|---:|",
    ])
    for row in report["domain_reports"]:
        lines.append(
            f"| {row['domain_id']} | {row['family']} | {row['name']} | "
            f"{row['mapping_status']} | {row['approved_mapping_count']} | "
            f"{row['proposed_mapping_count']} |"
        )
    lines.extend(["", f"> {report['interpretation']}", ""])
    return "\n".join(lines)


def _load_json(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"{path}: root must be a JSON object")
    return value


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--taxonomy", type=Path, default=TAXONOMY_PATH)
    parser.add_argument("--crosswalk", type=Path, default=CROSSWALK_PATH)
    parser.add_argument("--scenarios", type=Path, default=SCENARIO_PATH)
    parser.add_argument("--canonical-catalog", type=Path, default=CANONICAL_PATH)
    parser.add_argument("--format", choices=("markdown", "json"), default="markdown")
    parser.add_argument("--output", type=Path)
    parser.add_argument(
        "--fail-on-unmapped",
        action="store_true",
        help="return 1 when any taxonomy domain lacks an approved mapping",
    )
    args = parser.parse_args()
    try:
        report = build_uem_gap_report(
            _load_json(args.taxonomy),
            _load_json(args.crosswalk),
            _load_json(args.scenarios),
            _load_json(args.canonical_catalog),
        )
    except (OSError, json.JSONDecodeError, ValueError) as exc:
        print(f"UEM gap analysis failed: {exc}", file=sys.stderr)
        return 2
    rendered = (
        json.dumps(report, indent=2, sort_keys=True)
        if args.format == "json"
        else render_markdown(report)
    )
    if args.output:
        args.output.write_text(rendered + "\n", encoding="utf-8")
    else:
        print(rendered)
    return 1 if args.fail_on_unmapped and report["topology"]["domains_without_approved_edges"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
