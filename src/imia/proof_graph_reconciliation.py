"""M49: reconcile selected syntactic edges with declared edges.

Does not infer semantic necessity or promote claims. Input evidence is not
authenticated by its hash; use trusted locally generated M48 evidence.
"""
from hashlib import sha256
import json
from imia.proof_dependency_analysis import analyze_dependencies


def _hash(value):
    return sha256(json.dumps(value, sort_keys=True, separators=(",", ":"),
                             ensure_ascii=False, allow_nan=False).encode()).hexdigest()


def reconcile(declared, extracted):
    """Compare direct edges only over exactly the same selected node set."""
    if not isinstance(extracted, dict):
        raise ValueError("invalid extracted evidence")
    payload = dict(extracted)
    expected = payload.pop("evidence_sha256", None)
    if expected != _hash(payload):
        raise ValueError("extracted evidence digest mismatch")
    if payload.get("schema") != "imia.lean-selected-proof-graph/1.0":
        raise ValueError("unsupported extraction schema")
    if not payload.get("source_sha256") or not payload.get("audit_sha256"):
        raise ValueError("missing provenance")
    if payload.get("claim_promoted") is not False or payload.get("logical_necessity_proven") is not False:
        raise ValueError("unsupported assurance claim")
    root = payload.get("root")
    graph = payload.get("dependencies")
    if not isinstance(graph, dict) or not isinstance(declared, dict) or set(graph) != set(declared):
        raise ValueError("selected node sets must match")
    # Validate every component, not only nodes reachable from the root.
    for g in (declared, graph):
        analyze_dependencies(root=root, dependencies=g)
        for node in g:
            analyze_dependencies(root=node, dependencies=g)
    def edges(g):
        return {(a, b) for a, deps in g.items() for b in deps}
    d, e = edges(declared), edges(graph)
    def rows(s):
        return [{"source": a, "target": b} for a, b in sorted(s)]
    report = {"schema": "imia.proof-graph-reconciliation/1.0",
              "root": root, "source_sha256": payload.get("source_sha256"),
              "audit_sha256": payload.get("audit_sha256"),
              "extraction_evidence_sha256": expected,
              "declared_graph_sha256": _hash(declared),
              "matched": rows(d & e),
              "declared_not_observed": rows(d - e),
              "observed_not_declared": rows(e - d),
              "matching": sorted(d & e),
              "declared_only": sorted(d - e),
              "extracted_only": sorted(e - d),
              "scope": "selected direct syntactic references only",
              "status": "MATCH" if d == e else "REVIEW_REQUIRED",
              "semantic_necessity_proven": False,
              "logical_necessity_proven": False,
              "claim_promoted": False, "human_review_required": True,
              "removal_experiments": "not_run"}
    report["evidence_sha256"] = _hash(report)
    return report
