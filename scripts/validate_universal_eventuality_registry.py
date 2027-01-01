#!/usr/bin/env python3
"""Validate the universal registry against the canonical 160-event catalog.

Uses only Python's standard library. This validates identity and mapping metadata,
not the runtime correctness of event handlers or the truth of research claims.
"""
from __future__ import annotations

import json
import re

from jsonschema import Draft202012Validator
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "research/p-vs-np/eventuality"
CATALOG = BASE / "EVENTUALITY_CATALOG.json"
CATALOG_SCHEMA = BASE / "EVENTUALITY_CATALOG.schema.json"
REGISTRY = BASE / "UNIVERSAL_EVENTUALITY_REGISTRY.json"
SCHEMA = BASE / "UNIVERSAL_EVENTUALITY_REGISTRY.schema.json"
IDS = [f"E{i:03d}" for i in range(1, 161)]
DIMENSIONS = ["structural", "functional", "temporal", "dependency", "constraint",
              "causal", "evidence", "recovery", "governance", "learning"]
COVERAGE = ["detection", "classification", "handling", "evidence_persistence", "recovery", "governance"]
STATUSES = {"NOT_IMPLEMENTED", "NOT_TESTED", "PASS", "FAIL", "BLOCKED", "NOT_APPLICABLE"}


def fail(message: str) -> None:
    print(f"FAIL: {message}", file=sys.stderr)
    raise SystemExit(1)


def main() -> None:
    catalog = json.loads(CATALOG.read_text(encoding="utf-8"))
    registry = json.loads(REGISTRY.read_text(encoding="utf-8"))
    schema = json.loads(SCHEMA.read_text(encoding="utf-8"))
    catalog_schema = json.loads(CATALOG_SCHEMA.read_text(encoding="utf-8"))

    # Validate the schemas themselves and then validate both canonical data
    # artifacts. Previously this script checked selected fields only while
    # printing a misleading "schema contract" success message.
    Draft202012Validator.check_schema(schema)
    Draft202012Validator.check_schema(catalog_schema)
    for label, instance, contract in (
        ("canonical catalog", catalog, catalog_schema),
        ("universal registry", registry, schema),
    ):
        errors = sorted(
            Draft202012Validator(contract).iter_errors(instance),
            key=lambda error: (list(error.absolute_path), error.message),
        )
        if errors:
            first = errors[0]
            location = "/".join(str(part) for part in first.absolute_path) or "<root>"
            fail(f"{label} JSON Schema violation at {location}: {first.message}")

    if registry.get("catalog_schema") != catalog.get("schema"):
        fail("registry catalog_schema does not match canonical catalog schema identifier")
    if registry.get("catalog_ref") != "./EVENTUALITY_CATALOG.json":
        fail("registry catalog_ref must resolve to the adjacent canonical catalog")

    if catalog.get("event_count") != 160 or len(catalog.get("events", [])) != 160:
        fail("canonical catalog must declare and contain exactly 160 events")
    if registry.get("catalog_event_count") != 160 or len(registry.get("events", [])) != 160:
        fail("registry must declare and contain exactly 160 events")
    if schema.get("properties", {}).get("catalog_event_count", {}).get("const") != 160:
        fail("registry schema must constrain catalog_event_count to 160")

    source_ids = [event.get("event_id") for event in catalog["events"]]
    if source_ids != IDS or len(set(source_ids)) != len(IDS):
        fail("canonical catalog IDs must be unique, ordered, and exactly E001..E160")
    source = {event["event_id"]: event for event in catalog["events"]}
    rows = registry["events"]
    ids = [row.get("event_id") for row in rows]
    if ids != IDS or len(set(ids)) != 160:
        fail("registry IDs must be unique, ordered, and exactly E001..E160")

    if registry.get("tga_dimensions") != DIMENSIONS:
        fail("registry TGA dimensions do not match the universal ten-dimension contract")
    if registry.get("coverage_dimensions") != COVERAGE:
        fail("registry coverage dimensions do not match the six required dimensions")
    integrations = registry.get("authoritative_integrations", {})
    if integrations != {
        "event_store": "ResearchEventStore",
        "evidence_registry": "CampaignEvidenceRegistry",
        "governance": "TECT-X",
        "competing_registries_prohibited": True,
    }:
        fail("registry must extend existing authoritative stores and TECT-X")

    for row in rows:
        event_id = row["event_id"]
        original = source[event_id]
        for key in ("domain", "eventuality", "trigger", "precondition", "required_response",
                    "proposed_transition", "evidence_required", "failure_response",
                    "recovery_action", "terminal_disposition"):
            if row.get(key) != original.get(key):
                fail(f"{event_id}: canonical field {key!r} diverges from catalog")
        if row.get("mapping_status") not in {"UNMAPPED", "PARTIALLY_MAPPED", "MAPPED", "VERIFIED"}:
            fail(f"{event_id}: invalid mapping_status")
        tga = row.get("tga_assessment", {})
        if [x.get("dimension") for x in tga.get("dimensions", [])] != DIMENSIONS:
            fail(f"{event_id}: TGA dimension vector is incomplete or unordered")
        if tga.get("status") not in {"NOT_ASSESSED", "ASSESSED"}:
            fail(f"{event_id}: invalid TGA assessment status")
        coverage = row.get("coverage", {})
        if set(coverage) != set(COVERAGE) or any(v not in STATUSES for v in coverage.values()):
            fail(f"{event_id}: invalid six-dimension coverage record")
        if row["mapping_status"] == "UNMAPPED":
            if any(row.get(key) is not None for key in (
                "source_component", "transition_guard_ref", "rust_handler_ref",
                "lean_invariant_ref", "recovery_procedure_ref", "tested_commit"
            )) or row.get("test_refs") or row.get("evidence_artifact_refs"):
                fail(f"{event_id}: unmapped event cannot claim implementation/evidence references")
            if any(value == "PASS" for value in coverage.values()):
                fail(f"{event_id}: unmapped event cannot claim coverage PASS")
        if row["mapping_status"] == "PARTIALLY_MAPPED":
            if not row.get("source_component") or not row.get("test_refs"):
                fail(f"{event_id}: partially mapped event requires source component and test references")
            component = row["source_component"]
            component_path = ROOT / component
            if not component_path.is_file():
                fail(f"{event_id}: mapped source component does not exist: {component}")
            if row.get("rust_handler_ref") is not None:
                fail(f"{event_id}: classifier-only partial mapping cannot claim an event handler")
            if "classifier mapping only" not in row.get("mapping_notes", "").lower():
                fail(f"{event_id}: partial mapping must state its classifier-only assurance boundary")
            source_text = component_path.read_text(encoding="utf-8")
            for test_ref in row["test_refs"]:
                if test_ref.startswith("rust-test:"):
                    test_name = test_ref.removeprefix("rust-test:")
                    if (
                        not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", test_name)
                        or f"fn {test_name}(" not in source_text
                    ):
                        fail(f"{event_id}: referenced Rust test does not exist: {test_ref}")
                elif test_ref.startswith("workflow:"):
                    workflow_path = test_ref.removeprefix("workflow:")
                    workflow = Path(workflow_path)
                    if (
                        not workflow_path.startswith(".github/workflows/")
                        or workflow.suffix not in {".yml", ".yaml"}
                        or ".." in workflow.parts
                        or workflow_path not in row.get("affected_components", [])
                        or not (ROOT / workflow).is_file()
                    ):
                        fail(f"{event_id}: referenced workflow is not an affected repository workflow: {test_ref}")
                else:
                    fail(f"{event_id}: unsupported test reference format: {test_ref}")
            if any(value == "PASS" for value in row.get("coverage", {}).values()):
                fail(f"{event_id}: partial classifier mapping cannot claim six-dimensional coverage PASS")
        if row["mapping_status"] == "MAPPED":
            if not all(row.get(key) for key in (
                "source_component", "transition_guard_ref", "rust_handler_ref", "test_refs"
            )):
                fail(f"{event_id}: mapped event requires source, guard, handler and test references")
        if row["mapping_status"] == "VERIFIED":
            if not all(row.get(k) for k in ("source_component", "transition_guard_ref",
                                             "rust_handler_ref", "test_refs", "tested_commit")):
                fail(f"{event_id}: verified mapping is missing required implementation evidence")
            if not re.fullmatch(r"[0-9a-fA-F]{40}", row["tested_commit"]):
                fail(f"{event_id}: verified mapping requires a full tested commit SHA")
            if any(coverage[d] != "PASS" for d in COVERAGE):
                fail(f"{event_id}: verified mapping requires PASS across all six dimensions")
        dependencies = row.get("dependencies", {})
        upstream = dependencies.get("upstream_event_ids", [])
        downstream = dependencies.get("downstream_event_ids", [])
        for direction, references in (("upstream", upstream), ("downstream", downstream)):
            if len(references) != len(set(references)):
                fail(f"{event_id}: duplicate {direction} dependency reference")
            for reference in references:
                if reference == event_id:
                    fail(f"{event_id}: self-referential {direction} dependency")
                if reference not in source:
                    fail(f"{event_id}: unknown {direction} dependency {reference}")
        for dimension in COVERAGE:
            if coverage[dimension] == "PASS":
                if not row.get("test_refs") or not re.fullmatch(r"[0-9a-fA-F]{40}", row.get("tested_commit") or ""):
                    fail(f"{event_id}: PASS {dimension} requires test refs and exact tested commit")
    print("PASS: Draft 2020-12 schemas and canonical catalog linkage")
    print("PASS: 160 unique IDs E001-E160; 10 TGA dimensions; six coverage dimensions")
    print("PASS: no fabricated handler mappings or unbound PASS claims")
    mapped = sum(1 for row in rows if row["mapping_status"] in {"MAPPED", "VERIFIED"})
    print(f"STATUS: mapped={mapped}/160; unmapped_or_partial={160-mapped}/160")
    print("NOTE: metadata validation does not prove runtime handler coverage.")


if __name__ == "__main__":
    main()
