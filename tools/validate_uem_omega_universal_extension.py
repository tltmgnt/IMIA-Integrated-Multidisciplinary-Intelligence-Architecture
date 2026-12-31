#!/usr/bin/env python3
"""Validate the UEM-Ω universal taxonomy extension without promoting coverage."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_EXTENSION = ROOT / "research/p-vs-np/eventuality/UEM_OMEGA_UNIVERSAL_EXTENSION_V1.json"
DEFAULT_CATALOG = ROOT / "research/p-vs-np/eventuality/EVENTUALITY_CATALOG.json"
DEFAULT_MATRIX = ROOT / "docs/UEE_EVENTUALITY_MATRIX_V1.json"
EXPECTED_DOMAIN_IDS = {f"D{i:02d}" for i in range(1, 31)}
CANONICAL_ID = re.compile(r"E[0-9]{3}\\Z")


def validate(extension: Any, catalog: Any, matrix: Any) -> list[str]:
    errors: list[str] = []
    if not isinstance(extension, dict):
        return ["extension must be an object"]
    if extension.get("schema_version") != "imia.uem_omega.universal_extension.v1":
        errors.append("unsupported extension schema_version")
    if extension.get("status") != "PROPOSED_TAXONOMY_EXTENSION_NOT_COVERAGE_EVIDENCE":
        errors.append("extension status must remain non-authoritative")
    domains = extension.get("domains")
    if not isinstance(domains, list):
        return errors + ["domains must be a list"]
    ids = [d.get("domain_id") for d in domains if isinstance(d, dict)]
    if len(domains) != 30 or set(ids) != EXPECTED_DOMAIN_IDS or len(ids) != len(set(ids)):
        errors.append("extension must contain exactly the unique domain IDs D01-D30")
    for index, domain in enumerate(domains):
        if not isinstance(domain, dict):
            errors.append(f"domains[{index}] must be an object")
            continue
        for field in ("domain_id", "label", "scope"):
            if not isinstance(domain.get(field), str) or not domain[field].strip():
                errors.append(f"domains[{index}].{field} must be non-empty")
        if domain.get("mapping_status") != "NOT_ASSESSED":
            errors.append(f"domains[{index}] mapping_status must remain NOT_ASSESSED")
        if domain.get("coverage_status") != "NOT_ASSESSED":
            errors.append(f"domains[{index}] coverage_status must remain NOT_ASSESSED")
        if domain.get("canonical_event_ids") != [] or domain.get("operational_scenario_ids") != []:
            errors.append(f"domains[{index}] must not invent canonical or operational IDs")
    if extension.get("domain_count") != len(domains):
        errors.append("domain_count does not match domains")
    compatibility = extension.get("compatibility", {})
    if compatibility.get("existing_ids_are_immutable") is not True:
        errors.append("existing canonical and scenario IDs must be immutable")
    if compatibility.get("extension_domains_do_not_allocate_canonical_event_ids") is not True:
        errors.append("extension domains must not allocate canonical event IDs")
    events = catalog.get("events", []) if isinstance(catalog, dict) else []
    event_ids = [e.get("event_id") for e in events if isinstance(e, dict)]
    expected_events = {f"E{i:03d}" for i in range(1, 161)}
    if len(events) != 160 or set(event_ids) != expected_events or len(event_ids) != len(set(event_ids)):
        errors.append("canonical catalog must preserve exactly E001-E160")
    scenarios = matrix.get("scenarios", []) if isinstance(matrix, dict) else []
    scenario_ids = [s.get("id") for s in scenarios if isinstance(s, dict)]
    if len(scenarios) != 140 or len(scenario_ids) != 140 or len(scenario_ids) != len(set(scenario_ids)):
        errors.append("operational matrix must preserve 140 unique scenario IDs")
    if extension.get("scope", "").find("not an exhaustive enumeration") < 0:
        errors.append("scope must explicitly disclaim exhaustive enumeration")
    if extension.get("governance", {}).get("unknown_event_policy") is None:
        errors.append("unknown_event_policy is required")
    return errors


def main() -> int:
    paths = [Path(p) for p in sys.argv[1:4]] if len(sys.argv) >= 4 else [
        DEFAULT_EXTENSION, DEFAULT_CATALOG, DEFAULT_MATRIX
    ]
    try:
        extension, catalog, matrix = [json.loads(p.read_text(encoding="utf-8")) for p in paths]
    except (OSError, json.JSONDecodeError) as exc:
        print(f"LOAD_ERROR: {exc}", file=sys.stderr)
        return 2
    errors = validate(extension, catalog, matrix)
    if errors:
        print("\\n".join(f"ERROR: {e}" for e in errors), file=sys.stderr)
        return 1
    print("PASS: 30 universal taxonomy domains; canonical E001-E160 and 140 operational IDs preserved")
    print("PASS: taxonomy remains proposed; no semantic mapping or runtime coverage promoted")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
