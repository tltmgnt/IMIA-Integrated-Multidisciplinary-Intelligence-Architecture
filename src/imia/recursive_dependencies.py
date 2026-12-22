"""Collect a reachable graph from a caller-supplied export provider.

The provider is responsible for executing Lean and authenticating its output.
This module does not run Lean or establish proof validity.
"""
from dataclasses import asdict
import hashlib
import json
from typing import Callable

from imia.lean_dependency_graph import analyze_graph, parse_export
from imia.g6_candidate_execution import verify_candidate_record


def collect(root: str, export: Callable[[str], str], *, max_nodes: int = 1000) -> dict:
    if not isinstance(root, str) or not root.strip():
        raise ValueError("root required")
    if type(max_nodes) is not int or max_nodes < 1:
        raise ValueError("positive max_nodes required")
    pending = [root]
    seen = set()
    nodes = []
    failures = []
    while pending and len(seen) < max_nodes:
        name = pending.pop()
        if name in seen:
            continue
        seen.add(name)
        try:
            node = parse_export(export(name))
            if node.name != name:
                raise ValueError("export identity mismatch")
        except (ValueError, KeyError, OSError) as exc:
            failures.append({"name": name, "error": str(exc)})
            continue
        nodes.append(node)
        pending.extend(reversed(node.dependencies))
    remaining = sorted(set(pending) - seen)
    graph = analyze_graph(root, tuple(nodes))
    payload = {
        "schema": "imia.g6.recursive-dependencies.v1",
        "root": root,
        "declarations": [asdict(n) for n in sorted(nodes, key=lambda n: n.name)],
        "graph": asdict(graph),
        "failures": sorted(failures, key=lambda f: f["name"]),
        "unprocessed": remaining,
        "complete": not (remaining or failures or graph.unresolved or graph.cycles
                         or graph.value_unavailable or graph.errors),
        "proof_validity": "NOT_ASSESSED",
    }
    return {"payload": payload, "sha256": digest(payload)}


def digest(payload: dict) -> str:
    return hashlib.sha256(json.dumps(payload, sort_keys=True, separators=(",", ":"),
                                     allow_nan=False).encode()).hexdigest()


def bind_candidate(record: dict, graph: dict) -> dict:
    """Bind a collected graph to an accepted candidate record by identity.

    Digest checks detect accidental changes, not malicious forgery.
    """
    check = verify_candidate_record(record)
    if not check["matches"] or check["status"] != "LEAN_ACCEPTED":
        raise ValueError("accepted intact candidate required")
    if not isinstance(graph, dict) or set(graph) != {"payload", "sha256"}:
        raise ValueError("invalid graph envelope")
    p = graph["payload"]
    if not isinstance(p, dict) or p.get("schema") != "imia.g6.recursive-dependencies.v1":
        raise ValueError("invalid graph schema")
    if digest(p) != graph["sha256"]:
        raise ValueError("graph digest mismatch")
    candidate = record["payload"]
    if p.get("root") != candidate.get("theorem_name"):
        raise ValueError("theorem identity mismatch")
    # Replay from exported declarations rather than trusting stored summary.
    from imia.lean_dependency_graph import Declaration
    nodes = tuple(Declaration(n["name"], tuple(n["dependencies"]), n["value_available"])
                  for n in p["declarations"])
    replay = json.loads(json.dumps(asdict(analyze_graph(p["root"], nodes))))
    if replay != json.loads(json.dumps(p["graph"])):
        raise ValueError("graph replay mismatch")
    payload = {
        "schema": "imia.g6.candidate-dependency-binding.v1",
        "candidate_id": candidate["candidate_id"],
        "source_sha256": candidate["source_sha256"],
        "candidate_record_sha256": record["sha256"],
        "graph_sha256": graph["sha256"],
        "root": p["root"],
        "graph_replayed": True,
        "proof_validity": "NOT_ASSESSED",
        "authentication": "NOT_ASSESSED",
    }
    return {"payload": payload, "sha256": digest(payload)}
