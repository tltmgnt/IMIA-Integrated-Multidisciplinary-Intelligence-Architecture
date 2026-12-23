"""M49: reconcile declared and extracted selected proof-body graphs.

Inputs are evidence records, not proof of logical necessity. The caller must
independently validate provenance and execute Lean before relying on results.
"""
import hashlib
import json


def _hash(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True,
                                    separators=(",", ":")).encode()).hexdigest()


def _edges(graph):
    if not isinstance(graph, dict) or not graph:
        raise ValueError("nonempty graph required")
    nodes = set(graph)
    edges = set()
    for node, deps in graph.items():
        if not isinstance(node, str) or not node or not isinstance(deps, list):
            raise ValueError("invalid graph")
        if any(not isinstance(d, str) or d not in nodes for d in deps):
            raise ValueError("unknown dependency")
        if len(set(deps)) != len(deps):
            raise ValueError("duplicate dependency")
        edges.update((node, d) for d in deps)
    return nodes, edges


def reconcile(declared, extracted):
    """Compare only the same selected nodes; absence is not non-necessity."""
    if not isinstance(extracted, dict):
        raise ValueError("extraction record required")
    payload = dict(extracted)
    expected = payload.pop("evidence_sha256", None)
    if expected != _hash(payload):
        raise ValueError("extraction evidence digest mismatch")
    if payload.get("schema") != "imia.lean-selected-proof-graph/1.0":
        raise ValueError("unsupported extraction schema")
    a, ae = _edges(declared)
    b, be = _edges(payload["dependencies"])
    if a != b or payload.get("root") not in a:
        raise ValueError("selected node sets or root mismatch")
    if not payload.get("source_sha256") or not payload.get("audit_sha256"):
        raise ValueError("missing provenance")
    result = {
        "schema": "imia.proof-graph-reconciliation/1.0",
        "root": payload["root"],
        "source_sha256": payload["source_sha256"],
        "audit_sha256": payload["audit_sha256"],
        "extraction_evidence_sha256": expected,
        "declared_graph_sha256": _hash(declared),
        "matching": sorted(ae & be),
        "declared_only": sorted(ae - be),
        "extracted_only": sorted(be - ae),
        "scope": "selected direct proof-body references only",
        "logical_necessity_proven": False,
        "claim_promoted": False,
        "human_review_required": True,
        "removal_experiments": "not_run",
    }
    result["evidence_sha256"] = _hash(result)
    return result
