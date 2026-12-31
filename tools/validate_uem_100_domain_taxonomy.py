#!/usr/bin/env python3
"""Validate the non-authoritative 100-domain UEM taxonomy overlay.

This validator protects identity and mapping boundaries. It does not validate
runtime behavior, execute scenarios, or promote coverage/assurance status.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_PATH = ROOT / "docs/assurance/UEM_100_DOMAIN_TAXONOMY.json"
FAMILIES = (
    "structural", "functional", "temporal", "data", "agentic",
    "security", "distributed", "recovery", "epistemic", "governance",
)


def validate_taxonomy(value: Any) -> list[str]:
    """Return deterministic validation errors; malformed input never raises."""
    errors: list[str] = []
    if not isinstance(value, dict):
        return ["taxonomy must be an object"]
    if value.get("schema_version") != "imia.omega.uem_100_domain_overlay.v1":
        errors.append("unsupported schema_version")
    if value.get("taxonomy_id") != "imia.omega.uem_100_domain_overlay":
        errors.append("unexpected taxonomy_id")
    if value.get("authority") != "NON_AUTHORITATIVE_TAXONOMY_OVERLAY":
        errors.append("taxonomy must remain a non-authoritative overlay")
    if value.get("domain_count") != 100 or isinstance(value.get("domain_count"), bool):
        errors.append("domain_count must equal 100")
    if value.get("family_count") != 10 or isinstance(value.get("family_count"), bool):
        errors.append("family_count must equal 10")
    sources = value.get("source_authorities")
    expected_sources = {
        "operational_matrix": "docs/UEE_EVENTUALITY_MATRIX_V1.json",
        "canonical_event_catalog": "research/p-vs-np/eventuality/EVENTUALITY_CATALOG.json",
        "universal_event_registry": "research/p-vs-np/eventuality/UNIVERSAL_EVENTUALITY_REGISTRY.json",
    }
    if sources != expected_sources:
        errors.append("source_authorities must identify all three existing authoritative inventories")
    domains = value.get("domains")
    if not isinstance(domains, list):
        return errors + ["domains must be a list"]
    if len(domains) != 100:
        errors.append("domains must contain exactly 100 entries")

    ids: list[str] = []
    family_counts = {family: 0 for family in FAMILIES}
    names: set[tuple[str, str]] = set()
    for index, row in enumerate(domains):
        prefix = f"domains[{index}]"
        if not isinstance(row, dict):
            errors.append(f"{prefix} must be an object")
            continue
        expected_id = f"UEM-D{index + 1:03d}"
        if row.get("id") != expected_id:
            errors.append(f"{prefix}.id must be {expected_id}")
        ids.append(row.get("id"))
        family = row.get("family")
        if family not in family_counts:
            errors.append(f"{prefix}.family is invalid")
        else:
            family_counts[family] += 1
        for field in ("family_label", "name", "scope"):
            if not isinstance(row.get(field), str) or not row[field].strip():
                errors.append(f"{prefix}.{field} must be a non-empty string")
        name_key = (family, row.get("name"))
        if name_key in names:
            errors.append(f"{prefix} duplicates a name within its family")
        names.add(name_key)
        if row.get("scenario_mapping_status") != "UNMAPPED":
            errors.append(f"{prefix} cannot claim an unreviewed scenario mapping")
        if row.get("operational_scenario_refs") != []:
            errors.append(f"{prefix} cannot infer operational scenario references")
        if row.get("canonical_event_refs") != []:
            errors.append(f"{prefix} cannot infer canonical event references")
        if row.get("coverage_status") != "NOT_ASSESSED":
            errors.append(f"{prefix} cannot claim coverage without evidence")
    if len(set(ids)) != len(ids):
        errors.append("domain IDs must be unique")
    if any(count != 10 for count in family_counts.values()):
        errors.append("each of the ten families must contain exactly ten domains")
    return errors


def main() -> int:
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_PATH
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"taxonomy load failed: {exc}", file=sys.stderr)
        return 2
    errors = validate_taxonomy(value)
    if errors:
        print("\n".join(f"ERROR: {error}" for error in errors), file=sys.stderr)
        return 1
    print("VALID: 100 domains across 10 families; overlay only; no mappings or coverage promoted")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
