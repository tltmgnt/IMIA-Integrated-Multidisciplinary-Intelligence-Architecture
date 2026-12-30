#!/usr/bin/env python3
"""Fail-closed structural validator for the E14 160-event taxonomy and graph.

This validates specification integrity only. It does not claim that event
handlers exist, that any event has been exercised, or that assurance gates pass.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
REGISTRY = ROOT / "docs" / "E14_MASTER_EVENTUALITY_REGISTRY.json"
GRAPH = ROOT / "docs" / "E14_EVENT_DEPENDENCY_GRAPH.json"
EXPECTED = {f"EV-{n:03d}" for n in range(1, 161)}
DOMAINS = set("ABCDEFGHIJKLMNOP")
DISPOSITIONS = {"ACCEPT", "REJECT", "REVALIDATE", "ESCALATE", "BLOCK"}
STATUSES = {"SPECIFIED_NOT_IMPLEMENTED", "PARTIALLY_IMPLEMENTED", "IMPLEMENTED"}
EXECUTIONS = {"NOT_RUN", "PASS", "FAIL", "INCONCLUSIVE", "BLOCKED", "NOT_APPLICABLE"}
SHA = re.compile(r"^[0-9a-f]{40}$")
REQUIRED = {
    "id", "domain", "category", "title", "detection", "required_response", "canonical_event_id", "canonical_mapping_status", "canonical_mapping_evidence",
    "tect_x", "severity", "implementation_status", "execution_status",
    "required_evidence", "handler", "dependencies", "test_mapping",
}


def validate(registry: Any, graph: Any, root: Path = ROOT) -> list[str]:
    errors: list[str] = []
    if not isinstance(registry, dict):
        return ["master registry root must be an object"]
    if registry.get("registry_role") != "E14_CLASSIFICATION_OVERLAY_NOT_AUTHORITATIVE":
        errors.append("master taxonomy must be explicitly non-authoritative overlay")
    if registry.get("authoritative_source") != "research/p-vs-np/eventuality/UNIVERSAL_EVENTUALITY_REGISTRY.json":
        errors.append("taxonomy overlay must point to canonical universal event registry")
    if registry.get("schema_version") != "imia.e14.master_eventuality_registry.v1":
        errors.append("unsupported master registry schema")
    policy = registry.get("policy")
    if not isinstance(policy, dict):
        errors.append("policy must be an object")
        policy = {}
    for key in (
        "unknown_never_pass", "specification_is_not_execution",
        "implementation_status_must_be_explicit", "evidence_must_bind_exact_head",
        "stale_evidence_invalidates_dependents", "human_approval_required_for_acceptance",
        "event_coverage_is_not_handler_coverage", "acceptance_is_conjunctive",
    ):
        if policy.get(key) is not True:
            errors.append(f"policy.{key} must be true")

    canonical_path = root / "research/p-vs-np/eventuality/UNIVERSAL_EVENTUALITY_REGISTRY.json"
    try:
        canonical = json.loads(canonical_path.read_text(encoding="utf-8"))
        canonical_ids = {row.get("event_id") for row in canonical.get("events", []) if isinstance(row, dict)}
    except (OSError, json.JSONDecodeError) as exc:
        errors.append(f"cannot load canonical universal registry: {exc}")
        canonical_ids = set()
    if len(canonical_ids) != 160:
        errors.append("canonical universal registry must expose 160 event IDs")

    rows = registry.get("scenarios")
    if not isinstance(rows, list):
        return errors + ["scenarios must be an array"]
    ids: list[str] = []
    for index, row in enumerate(rows):
        if not isinstance(row, dict):
            errors.append(f"scenario[{index}] must be an object")
            continue
        missing = REQUIRED - row.keys()
        if missing:
            errors.append(f"scenario[{index}] missing fields: {', '.join(sorted(missing))}")
            continue
        event_id = row["id"]
        if not isinstance(event_id, str):
            errors.append(f"scenario[{index}] has invalid id")
            continue
        ids.append(event_id)
        if row["domain"] not in DOMAINS:
            errors.append(f"{event_id}: invalid domain")
        for key in ("title", "category", "detection", "required_response", "handler"):
            if not isinstance(row[key], str) or not row[key].strip():
                errors.append(f"{event_id}: {key} must be non-empty text")
        if row["canonical_mapping_status"] not in {"UNMAPPED", "PROPOSED", "REVIEWED"}:
            errors.append(f"{event_id}: invalid canonical mapping status")
        if row["canonical_mapping_status"] == "UNMAPPED" and (row["canonical_event_id"] is not None or row["canonical_mapping_evidence"] is not None):
            errors.append(f"{event_id}: unmapped taxonomy event cannot claim canonical linkage")
        if row["canonical_mapping_status"] == "PROPOSED":
            if not isinstance(row["canonical_event_id"], str) or row["canonical_event_id"] not in canonical_ids:
                errors.append(f"{event_id}: proposed mapping must reference an existing canonical E001..E160 ID")
            if not isinstance(row["canonical_mapping_evidence"], str) or not row["canonical_mapping_evidence"].strip():
                errors.append(f"{event_id}: proposed mapping requires review evidence")
        if row["canonical_mapping_status"] == "REVIEWED":
            errors.append(f"{event_id}: REVIEWED mapping requires a separate human-reviewed mapping dossier; validator will not self-certify it")
        if row["tect_x"] not in DISPOSITIONS:
            errors.append(f"{event_id}: invalid TECT-X disposition")
        if row["severity"] not in {"HIGH", "BLOCKING"}:
            errors.append(f"{event_id}: invalid severity")
        if row["implementation_status"] not in STATUSES:
            errors.append(f"{event_id}: invalid implementation status")
        if row["execution_status"] not in EXECUTIONS:
            errors.append(f"{event_id}: invalid execution status")
        if row["implementation_status"] == "SPECIFIED_NOT_IMPLEMENTED" and row["execution_status"] == "PASS":
            errors.append(f"{event_id}: unimplemented event cannot PASS")
        evidence = row["required_evidence"]
        if not isinstance(evidence, list) or not evidence or not all(isinstance(x, str) and x.strip() for x in evidence):
            errors.append(f"{event_id}: required_evidence must be non-empty strings")
        deps = row["dependencies"]
        if not isinstance(deps, list) or not all(isinstance(x, str) for x in deps):
            errors.append(f"{event_id}: dependencies must be an array of event IDs")
        elif len(deps) != len(set(deps)) or event_id in deps or any(x not in EXPECTED for x in deps):
            errors.append(f"{event_id}: dependencies contain duplicates, self-links, or unknown EV IDs")
        mapping = row["test_mapping"]
        if not isinstance(mapping, dict) or not isinstance(mapping.get("path"), str) or not isinstance(mapping.get("test"), str):
            errors.append(f"{event_id}: invalid test_mapping")
        else:
            base = root.resolve()
            path = (base / mapping["path"]).resolve()
            try:
                path.relative_to(base)
            except ValueError:
                errors.append(f"{event_id}: test mapping escapes repository")
            else:
                if not path.is_file():
                    errors.append(f"{event_id}: mapped test file does not exist")
                elif mapping["test"] not in path.read_text(encoding="utf-8"):
                    errors.append(f"{event_id}: mapped test symbol not found")
    if len(ids) != len(set(ids)):
        errors.append("duplicate master event IDs")
    groups = registry.get("groups")
    if not isinstance(groups, list) or len(groups) != 16:
        errors.append("master taxonomy must define exactly 16 domains")
    else:
        for index, group in enumerate(groups):
            expected = (f"EV-{index * 10 + 1:03d}", f"EV-{index * 10 + 10:03d}")
            if not isinstance(group, dict) or group.get("id") != chr(65 + index) or group.get("range") != f"{expected[0]}–{expected[1]}":
                errors.append(f"domain group {index + 1} has an invalid identity or range")
    if set(ids) != EXPECTED:
        errors.append("master event IDs must be exactly EV-001 through EV-160")

    if not isinstance(graph, dict):
        return errors + ["dependency graph root must be an object"]
    if graph.get("graph_role") != "E14_TAXONOMY_RELATION_VIEW_NOT_CANONICAL_EVENT_DEPENDENCY_AUTHORITY":
        errors.append("graph must be explicitly scoped as an E14 taxonomy relation view")
    if graph.get("schema_version") != "imia.e14.event_dependency_graph.v1":
        errors.append("unsupported dependency graph schema")
    nodes = graph.get("nodes")
    edges = graph.get("edges")
    if not isinstance(nodes, list) or len(nodes) != 160 or not all(isinstance(node, str) for node in nodes) or set(nodes) != EXPECTED:
        errors.append("dependency graph nodes must equal the 160 master event IDs")
        nodes = []
    if not isinstance(edges, list):
        errors.append("dependency graph edges must be an array")
        edges = []
    seen_edges: set[tuple[str, str, str]] = set()
    adjacency = {node: set() for node in nodes}
    indegree = {node: 0 for node in nodes}
    for index, edge in enumerate(edges):
        if not isinstance(edge, dict):
            errors.append(f"edge[{index}] must be an object")
            continue
        source, target, kind = edge.get("from"), edge.get("to"), edge.get("kind")
        if not isinstance(source, str) or not isinstance(target, str) or source not in EXPECTED or target not in EXPECTED or not isinstance(kind, str) or not kind.strip():
            errors.append(f"edge[{index}] has invalid endpoint or kind")
            continue
        key = (source, target, kind)
        if key in seen_edges:
            errors.append(f"duplicate dependency edge: {key}")
        seen_edges.add(key)
        # If the node inventory is malformed, report that structural error
        # without turning validation into an uncontrolled KeyError.
        if source in adjacency and target in adjacency and target not in adjacency[source]:
            adjacency[source].add(target)
            indegree[target] += 1
    if nodes:
        ready = [node for node, degree in indegree.items() if degree == 0]
        visited = 0
        while ready:
            node = ready.pop()
            visited += 1
            for target in adjacency[node]:
                indegree[target] -= 1
                if indegree[target] == 0:
                    ready.append(target)
        if visited != len(nodes):
            errors.append("taxonomy dependency graph contains a cycle")
    invariants = graph.get("invariants")
    if not isinstance(invariants, list) or not invariants or not all(isinstance(x, str) and x for x in invariants):
        errors.append("dependency graph invariants must be non-empty strings")
    return errors


def main() -> int:
    try:
        registry = json.loads(REGISTRY.read_text(encoding="utf-8"))
        graph = json.loads(GRAPH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"FAIL: cannot load master registry/graph: {exc}", file=sys.stderr)
        return 1
    errors = validate(registry, graph)
    if errors:
        print("\n".join(f"FAIL: {error}" for error in errors), file=sys.stderr)
        return 1
    specified = sum(row["implementation_status"] == "SPECIFIED_NOT_IMPLEMENTED" for row in registry["scenarios"])
    print(f"PASS: 160 unique event specifications; {specified} explicitly unimplemented; dependency graph structurally valid; no handler execution claimed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
