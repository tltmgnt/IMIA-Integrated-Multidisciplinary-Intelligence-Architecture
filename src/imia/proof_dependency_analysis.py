"""M47: bounded, reviewed lemma-removal experiments.

The dependency graph is supplied by the caller, not extracted from Lean.
A failed variant is not a proof of logical necessity.
"""
from hashlib import sha256
import json
from typing import Mapping

from imia.proof_reproduction import reproduce


def _hash(value):
    return sha256(json.dumps(value, sort_keys=True, separators=(",", ":"),
                             ensure_ascii=False, allow_nan=False).encode()).hexdigest()


def analyze_dependencies(*, root, dependencies):
    """Return reachable dependency order; reject cycles and missing nodes."""
    if not isinstance(dependencies, dict) or not 1 <= len(dependencies) <= 100:
        raise ValueError("provide 1..100 dependency nodes")
    if not isinstance(root, str) or root not in dependencies:
        raise ValueError("root missing")
    for node, deps in dependencies.items():
        if not isinstance(node, str) or not node or not isinstance(deps, list):
            raise ValueError("invalid dependency graph")
        if any(not isinstance(d, str) or d not in dependencies for d in deps):
            raise ValueError("missing dependency")
        if len(set(deps)) != len(deps):
            raise ValueError("duplicate dependency")
    active, done, order = set(), set(), []
    def visit(node):
        if node in active:
            raise ValueError("dependency cycle")
        if node in done:
            return
        active.add(node)
        for dep in sorted(dependencies[node]):
            visit(dep)
        active.remove(node)
        done.add(node)
        order.append(node)
    visit(root)
    return {"root": root, "order": order,
            "unreachable": sorted(set(dependencies) - done),
            "graph_sha256": _hash(dependencies),
            "graph_source": "CALLER_DECLARED",
            "actual_lean_dependencies_verified": False}


def run_removal_experiments(*, root, dependencies, baseline, variants,
                            max_experiments=10):
    """Run reviewed baseline and separately reviewed removal variants.

    Each job contains the keyword arguments for M46 reproduce. Variant keys
    identify removed lemmas. The caller must review that each variant changes
    only the intended dependency and preserves the theorem statement.
    """
    graph = analyze_dependencies(root=root, dependencies=dependencies)
    if type(max_experiments) is not int or not 1 <= max_experiments <= 100:
        raise ValueError("invalid experiment budget")
    if not isinstance(baseline, Mapping) or not isinstance(variants, dict):
        raise ValueError("baseline and variants required")
    if len(variants) > max_experiments:
        raise ValueError("experiment budget exceeded")
    reachable = set(graph["order"]) - {root}
    if any(k not in reachable for k in variants):
        raise ValueError("variant must identify a reachable non-root lemma")
    if any(not isinstance(v, Mapping) for v in variants.values()):
        raise ValueError("invalid variant")
    def execute(job):
        try:
            return reproduce(**dict(job))
        except (ValueError, OSError, TypeError) as exc:
            return {"gate": "BLOCKED", "error": str(exc)}
    base = execute(baseline)
    rows = []
    for key in sorted(variants):
        if base.get("gate") != "REVIEW_REQUIRED":
            rows.append({"lemma": key, "status": "BASELINE_BLOCKED"})
            continue
        result = execute(variants[key])
        status = ("VARIANT_ACCEPTED_REVIEW_REQUIRED"
                  if result.get("gate") == "REVIEW_REQUIRED"
                  else "VARIANT_BLOCKED")
        rows.append({"lemma": key, "status": status, "result": result})
    payload = {"schema": "imia.proof-dependency-experiments/1.0",
               "graph": graph, "baseline": base, "experiments": rows,
               "untested_lemmas": sorted(reachable - set(variants)),
               "logical_necessity_proven": False,
               "semantic_removal_verified": False,
               "claim_promoted": False, "human_review_required": True}
    payload["evidence_sha256"] = _hash(payload)
    return payload
