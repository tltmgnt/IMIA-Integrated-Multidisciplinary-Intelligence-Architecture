#!/usr/bin/env python3
"""Validate the UEM-Ω universal taxonomy extension without promoting coverage."""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_EXTENSION = ROOT / "research/p-vs-np/eventuality/UEM_OMEGA_UNIVERSAL_EXTENSION_V1.json"
DEFAULT_CATALOG = ROOT / "research/p-vs-np/eventuality/EVENTUALITY_CATALOG.json"
DEFAULT_MATRIX = ROOT / "docs/UEE_EVENTUALITY_MATRIX_V1.json"
EXPECTED_DOMAIN_IDS = {f"D{i:02d}" for i in range(1, 31)}
EXPECTED_EVENT_IDS = {f"E{i:03d}" for i in range(1, 161)}
EXPECTED_DISCOVERY_CLASSES = {
    "KNOWN", "UNKNOWN", "COMPOUND", "EMERGENT", "ADVERSARIAL",
    "TEMPORAL", "DISTRIBUTED", "EPISTEMIC", "GOVERNANCE", "META_ASSURANCE",
}
EXPECTED_LIFECYCLE_DIMENSIONS = {
    "detection", "classification", "handling", "evidence_persistence",
    "recovery", "governance",
}
EXPECTED_TGA_DIMENSIONS = {
    "structural", "functional", "temporal", "dependency", "constraint",
    "causal", "evidence", "recovery", "governance", "learning",
}


def _unique_string_list(value: Any, expected: set[str], field: str, errors: list[str]) -> None:
    if not isinstance(value, list) or any(not isinstance(item, str) for item in value):
        errors.append(f"{field} must be a list of strings")
        return
    if len(value) != len(set(value)) or set(value) != expected:
        errors.append(f"{field} must contain exactly the expected unique values")


def validate(extension: Any, catalog: Any, matrix: Any) -> list[str]:
    """Return all detected contract violations; malformed inputs never raise."""
    errors: list[str] = []
    if not isinstance(extension, dict):
        return ["extension must be an object"]
    if not isinstance(catalog, dict):
        errors.append("canonical catalog must be an object")
        catalog = {}
    if not isinstance(matrix, dict):
        errors.append("operational matrix must be an object")
        matrix = {}

    if extension.get("schema_version") != "imia.uem_omega.universal_extension.v1":
        errors.append("unsupported extension schema_version")
    if extension.get("status") != "PROPOSED_TAXONOMY_EXTENSION_NOT_COVERAGE_EVIDENCE":
        errors.append("extension status must remain non-authoritative")

    _unique_string_list(extension.get("discovery_classes"), EXPECTED_DISCOVERY_CLASSES,
                        "discovery_classes", errors)
    _unique_string_list(extension.get("lifecycle_dimensions"), EXPECTED_LIFECYCLE_DIMENSIONS,
                        "lifecycle_dimensions", errors)
    _unique_string_list(extension.get("tga_dimensions"), EXPECTED_TGA_DIMENSIONS,
                        "tga_dimensions", errors)

    domains = extension.get("domains")
    if not isinstance(domains, list):
        errors.append("domains must be a list")
        domains = []
    ids = [d.get("domain_id") for d in domains if isinstance(d, dict)]
    valid_ids = [item for item in ids if isinstance(item, str)]
    if (len(domains) != 30 or len(ids) != len(domains) or len(valid_ids) != len(ids)
            or set(valid_ids) != EXPECTED_DOMAIN_IDS or len(valid_ids) != len(set(valid_ids))):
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
        if domain.get("examples_are_noncanonical") is not True:
            errors.append(f"domains[{index}] examples must remain explicitly noncanonical")

    if extension.get("domain_count") != len(domains):
        errors.append("domain_count does not match domains")

    compatibility = extension.get("compatibility")
    if not isinstance(compatibility, dict):
        errors.append("compatibility must be an object")
        compatibility = {}
    if compatibility.get("existing_ids_are_immutable") is not True:
        errors.append("existing canonical and scenario IDs must be immutable")
    if compatibility.get("extension_domains_do_not_allocate_canonical_event_ids") is not True:
        errors.append("extension domains must not allocate canonical event IDs")
    if compatibility.get("lexical_or_taxonomic_relationships_are_not_approved_semantic_mappings") is not True:
        errors.append("taxonomy must not imply approved semantic mappings")

    events = catalog.get("events")
    if not isinstance(events, list):
        errors.append("canonical catalog events must be a list")
        events = []
    event_ids = [e.get("event_id") for e in events if isinstance(e, dict)]
    valid_event_ids = [item for item in event_ids if isinstance(item, str)]
    if (len(events) != 160 or len(event_ids) != len(events) or len(valid_event_ids) != len(event_ids)
            or set(valid_event_ids) != EXPECTED_EVENT_IDS
            or len(valid_event_ids) != len(set(valid_event_ids))):
        errors.append("canonical catalog must preserve exactly E001-E160")

    scenarios = matrix.get("scenarios")
    if not isinstance(scenarios, list):
        errors.append("operational matrix scenarios must be a list")
        scenarios = []
    scenario_ids = [s.get("id") for s in scenarios if isinstance(s, dict)]
    valid_scenario_ids = [item for item in scenario_ids if isinstance(item, str) and item]
    if (len(scenarios) != 140 or len(scenario_ids) != len(scenarios)
            or len(valid_scenario_ids) != len(scenario_ids)
            or len(valid_scenario_ids) != len(set(valid_scenario_ids))):
        errors.append("operational matrix must preserve 140 unique scenario IDs")

    scope = extension.get("scope")
    if not isinstance(scope, str) or "not an exhaustive enumeration" not in scope:
        errors.append("scope must explicitly disclaim exhaustive enumeration")
    governance = extension.get("governance")
    if not isinstance(governance, dict):
        errors.append("governance must be an object")
    elif not isinstance(governance.get("unknown_event_policy"), str) or not governance["unknown_event_policy"].strip():
        errors.append("unknown_event_policy is required")
    return errors


def main() -> int:
    if len(sys.argv) not in (1, 4):
        print("USAGE: validate_uem_omega_universal_extension.py [EXTENSION CATALOG MATRIX]",
              file=sys.stderr)
        return 2
    paths = [Path(p) for p in sys.argv[1:]] if len(sys.argv) == 4 else [
        DEFAULT_EXTENSION, DEFAULT_CATALOG, DEFAULT_MATRIX
    ]
    try:
        extension, catalog, matrix = [
            json.loads(path.read_text(encoding="utf-8")) for path in paths
        ]
    except (OSError, json.JSONDecodeError) as exc:
        print(f"LOAD_ERROR: {exc}", file=sys.stderr)
        return 2
    errors = validate(extension, catalog, matrix)
    if errors:
        print("\n".join(f"ERROR: {error}" for error in errors), file=sys.stderr)
        return 1
    print("PASS: 30 universal taxonomy domains; canonical E001-E160 and 140 operational IDs preserved")
    print("PASS: taxonomy remains proposed; no semantic mapping or runtime coverage promoted")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
