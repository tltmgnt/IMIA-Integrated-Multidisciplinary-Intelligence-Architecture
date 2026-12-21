"""Typed scientific provenance graph; relationships do not prove scientific truth."""
from collections import deque
from dataclasses import asdict, dataclass, field
import json
from pathlib import Path

NODE_TYPES = {"source", "evidence", "claim", "model", "experiment", "verification", "result"}
EDGE_TYPES = {
    "provides", "supports", "contradicts", "tests", "validates",
    "derived_from", "depends_on", "produces",
}
_ALLOWED_PAIRS = {
    "provides": {("source", "evidence")},
    "supports": {("evidence", "claim")},
    "contradicts": {("evidence", "claim")},
    "tests": {("experiment", "claim"), ("experiment", "model")},
    "validates": {("verification", "claim"), ("verification", "model"),
                  ("verification", "result")},
    "produces": {("experiment", "evidence"), ("experiment", "result"),
                 ("model", "result")},
    "derived_from": None,
    "depends_on": None,
}


@dataclass(frozen=True)
class KnowledgeNode:
    node_id: str
    node_type: str
    label: str
    metadata: dict = field(default_factory=dict)


@dataclass(frozen=True)
class KnowledgeEdge:
    source: str
    target: str
    relation: str
    metadata: dict = field(default_factory=dict)


class ScientificKnowledgeGraph:
    """Explicit, deterministic graph for source-to-claim traceability.

    Edges point from origin/prerequisite to dependent/result. Nodes and edges are
    caller-registered; this class does not infer semantic relationships.
    """

    def __init__(self, nodes=(), edges=()):
        self._nodes = {}
        self._edges = {}
        for node in nodes:
            self.add_node(**(asdict(node) if isinstance(node, KnowledgeNode) else node))
        for edge in edges:
            self.add_edge(**(asdict(edge) if isinstance(edge, KnowledgeEdge) else edge))

    @property
    def nodes(self):
        return tuple(self._nodes[k] for k in sorted(self._nodes))

    @property
    def edges(self):
        return tuple(self._edges[k] for k in sorted(self._edges))

    def add_node(self, node_id, node_type, label, metadata=None):
        if not isinstance(node_id, str) or not node_id.strip():
            raise ValueError("node_id must be a nonempty string")
        if node_id in self._nodes:
            raise ValueError(f"duplicate node: {node_id}")
        if node_type not in NODE_TYPES:
            raise ValueError(f"unsupported node_type: {node_type}")
        if not isinstance(label, str) or not label.strip():
            raise ValueError("label must be a nonempty string")
        if metadata is not None and not isinstance(metadata, dict):
            raise ValueError("metadata must be a dictionary")
        node = KnowledgeNode(node_id, node_type, label, dict(metadata or {}))
        self._nodes[node_id] = node
        return node

    def add_edge(self, source, target, relation, metadata=None):
        if source not in self._nodes or target not in self._nodes:
            raise ValueError("edge endpoints must already exist")
        if source == target:
            raise ValueError("self-referential edges are not allowed")
        if relation not in EDGE_TYPES:
            raise ValueError(f"unsupported relation: {relation}")
        pair = (self._nodes[source].node_type, self._nodes[target].node_type)
        allowed = _ALLOWED_PAIRS[relation]
        if allowed is not None and pair not in allowed:
            raise ValueError(f"invalid endpoint types for {relation}: {pair}")
        if metadata is not None and not isinstance(metadata, dict):
            raise ValueError("metadata must be a dictionary")
        edge = KnowledgeEdge(source, target, relation, dict(metadata or {}))
        key = (source, target, relation)
        if key in self._edges:
            raise ValueError(f"duplicate edge: {key}")
        self._edges[key] = edge
        return edge

    def validate(self):
        """Return deterministic structural validation errors (empty means valid)."""
        errors = []
        for key, edge in sorted(self._edges.items()):
            if edge.source not in self._nodes or edge.target not in self._nodes:
                errors.append(f"missing endpoint: {key}")
            elif edge.relation not in EDGE_TYPES:
                errors.append(f"unsupported relation: {key}")
        return errors

    def upstream(self, node_id, include_self=False):
        """Return all transitive origins/prerequisites in deterministic order."""
        return self._traverse(node_id, reverse=True, include_self=include_self)

    def downstream(self, node_id, include_self=False):
        """Return all transitive dependents/results in deterministic order."""
        return self._traverse(node_id, reverse=False, include_self=include_self)

    def _traverse(self, node_id, reverse, include_self):
        if node_id not in self._nodes:
            raise ValueError(f"unknown node: {node_id}")
        adjacency = {key: set() for key in self._nodes}
        for edge in self._edges.values():
            a, b = (edge.target, edge.source) if reverse else (edge.source, edge.target)
            adjacency[a].add(b)
        seen = {node_id}
        queue = deque([node_id])
        while queue:
            current = queue.popleft()
            for nxt in sorted(adjacency[current]):
                if nxt not in seen:
                    seen.add(nxt)
                    queue.append(nxt)
        if not include_self:
            seen.remove(node_id)
        return sorted(seen)

    def paths(self, source, target, max_paths=100):
        """Enumerate deterministic simple paths, bounded to prevent path explosion."""
        if source not in self._nodes or target not in self._nodes:
            raise ValueError("unknown path endpoint")
        if not isinstance(max_paths, int) or max_paths < 1:
            raise ValueError("max_paths must be a positive integer")
        adjacency = {key: [] for key in self._nodes}
        for edge in self._edges.values():
            adjacency[edge.source].append(edge.target)
        for values in adjacency.values():
            values.sort()
        found = []
        stack = [(source, [source])]
        while stack and len(found) < max_paths:
            current, path = stack.pop()
            if current == target:
                found.append(path)
                continue
            for nxt in reversed(adjacency[current]):
                if nxt not in path:
                    stack.append((nxt, path + [nxt]))
        return found

    def trace_claim(self, claim_id):
        """Return a claim plus its full upstream node/edge provenance."""
        if claim_id not in self._nodes or self._nodes[claim_id].node_type != "claim":
            raise ValueError("claim_id must identify a claim node")
        upstream = set(self.upstream(claim_id))
        included = upstream | {claim_id}
        return {
            "claim": asdict(self._nodes[claim_id]),
            "nodes": [asdict(self._nodes[n]) for n in sorted(included)],
            "edges": [asdict(e) for e in self.edges
                      if e.source in included and e.target in included],
        }

    def to_dict(self):
        return {
            "schema_version": 1,
            "nodes": [asdict(n) for n in self.nodes],
            "edges": [asdict(e) for e in self.edges],
        }

    def save(self, path):
        Path(path).write_text(json.dumps(self.to_dict(), indent=2, sort_keys=True,
                                         allow_nan=False), encoding="utf-8")

    @classmethod
    def from_dict(cls, data):
        if data.get("schema_version") != 1:
            raise ValueError("unsupported knowledge graph schema")
        return cls(data.get("nodes", []), data.get("edges", []))

    @classmethod
    def from_audit_bundle(cls, bundle):
        """Import explicit source/evidence/review/decision links from audit schema 1."""
        if bundle.get("schema_version") != 1:
            raise ValueError("unsupported audit schema")
        graph = cls()
        claim_id = f"claim:{bundle['claim_id']}"
        graph.add_node(claim_id, "claim", bundle["statement"],
                       {"claim_id": bundle["claim_id"], "author": bundle["author"]})
        for record in sorted(bundle["records"], key=lambda x: x["evidence_id"]):
            source_id = f"source:{record['source_id']}"
            evidence_id = f"evidence:{record['evidence_id']}"
            if source_id not in graph._nodes:
                graph.add_node(source_id, "source", record["source_id"])
            graph.add_node(evidence_id, "evidence", record.get("description") or record["evidence_id"],
                           {"evidence_id": record["evidence_id"],
                            "locator": record.get("locator", ""),
                            "source_version": record.get("source_version", "")})
            graph.add_edge(source_id, evidence_id, "provides")
        for review in sorted(bundle["assessments"],
                             key=lambda x: (x["evidence_id"], x["reviewer"])):
            evidence_id = f"evidence:{review['evidence_id']}"
            if evidence_id not in graph._nodes:
                raise ValueError(f"assessment references unknown evidence: {review['evidence_id']}")
            relation = review["relation"]
            if relation in {"supports", "contradicts"}:
                graph.add_edge(evidence_id, claim_id, relation,
                               {"reviewer": review["reviewer"],
                                "rationale": review["rationale"]})
        verification_id = f"verification:{bundle['claim_id']}"
        graph.add_node(verification_id, "verification", "Governed evidence assessment",
                       {"reviewer": bundle["reviewer"], "rationale": bundle["rationale"]})
        graph.add_edge(verification_id, claim_id, "validates",
                       {"decision": bundle["decision"]})
        return graph
