"""Cross-problem evidence and dependency intelligence.

This is a deterministic, read-only graph assessment layer. Shared mathematical
structure is a transfer candidate, never an implicit transfer of proof or truth.
Evidence digests are caller-supplied identifiers; artifacts are not inspected.
"""
from dataclasses import asdict, dataclass
import hashlib
import json
import re

NODE_KINDS = frozenset({"PROBLEM", "CAMPAIGN", "STATEMENT", "EVIDENCE",
                        "LEMMA", "CONJECTURE", "CANDIDATE", "PROOF_OBLIGATION"})
EDGE_TYPES = frozenset({"DEPENDS_ON", "SUPPORTS", "CONTRADICTS",
                         "REUSES_DEFINITION", "POTENTIALLY_TRANSFERABLE", "SUPERSEDES"})
TRANSFER_STATES = frozenset({"UNREVIEWED", "ACCEPTED", "REJECTED", "INCONCLUSIVE"})
ZERO = "0" * 64


def _canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False).encode("utf-8")


def _digest(value):
    return hashlib.sha256(_canonical(value)).hexdigest()


def _required(value, name):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(name + " is required")


def _sha(value, name, optional=False):
    if optional and value == "":
        return
    if not isinstance(value, str) or not re.fullmatch(r"[0-9a-f]{64}", value):
        raise ValueError(name + " must be lowercase SHA-256")


@dataclass(frozen=True)
class EvidenceNode:
    node_id: str
    kind: str
    problem_id: str
    statement_id: str
    statement_version: int
    statement_sha256: str
    source_sha256: str
    artifact_sha256: str = ""
    label: str = ""

    def validate(self):
        for name in ("node_id", "problem_id", "statement_id"):
            _required(getattr(self, name), name)
        if self.kind not in NODE_KINDS:
            raise ValueError("unsupported node kind")
        if isinstance(self.statement_version, bool) or not isinstance(self.statement_version, int) or self.statement_version < 1:
            raise ValueError("statement_version must be a positive integer")
        for name in ("statement_sha256", "source_sha256"):
            _sha(getattr(self, name), name)
        _sha(self.artifact_sha256, "artifact_sha256", optional=True)


@dataclass(frozen=True)
class EvidenceEdge:
    edge_id: str
    source_id: str
    target_id: str
    relation: str
    mapping_sha256: str = ""
    review_status: str = "UNREVIEWED"
    note: str = ""

    def validate(self, nodes_by_id):
        for name in ("edge_id", "source_id", "target_id"):
            _required(getattr(self, name), name)
        if self.relation not in EDGE_TYPES:
            raise ValueError("unsupported relation")
        if self.review_status not in TRANSFER_STATES:
            raise ValueError("unsupported transfer review status")
        _sha(self.mapping_sha256, "mapping_sha256", optional=True)
        source, target = nodes_by_id.get(self.source_id), nodes_by_id.get(self.target_id)
        if self.relation == "POTENTIALLY_TRANSFERABLE":
            if not self.mapping_sha256:
                raise ValueError("transfer proposal requires mapping/assumption digest")
            if self.review_status != "UNREVIEWED" and self.review_status not in TRANSFER_STATES:
                raise ValueError("invalid transfer review status")
        elif self.mapping_sha256 or self.review_status != "UNREVIEWED":
            raise ValueError("mapping and review status apply only to transfer proposals")
        if source and target and source.problem_id != target.problem_id:
            if self.relation != "POTENTIALLY_TRANSFERABLE":
                raise ValueError("cross-problem relation must be an explicit transfer proposal")


@dataclass(frozen=True)
class EvidenceDependencyGraph:
    graph_id: str
    nodes: tuple[EvidenceNode, ...]
    edges: tuple[EvidenceEdge, ...]
    graph_sha256: str


@dataclass(frozen=True)
class GraphAssessment:
    graph_id: str
    graph_sha256: str
    node_count: int
    edge_count: int
    dangling_edge_ids: tuple[str, ...]
    dependency_cycles: tuple[tuple[str, ...], ...]
    stale_node_ids: tuple[str, ...]
    transfer_proposal_ids: tuple[str, ...]
    unreviewed_transfer_ids: tuple[str, ...]
    rejected_transfer_ids: tuple[str, ...]
    unresolved_conflict_edge_ids: tuple[str, ...]
    blocked_node_ids: tuple[str, ...]
    shared_structure_pairs: tuple[tuple[str, str], ...]
    dependency_coverage: float
    proof_validity: str = "NOT_VERIFIED"
    theorem_resolution: str = "NOT_ASSESSED"
    claim_state_mutated: bool = False
    assessment_sha256: str = ""


def graph_payload(graph_id, nodes, edges):
    return {"graph_id": graph_id, "nodes": [asdict(x) for x in nodes],
            "edges": [asdict(x) for x in edges]}


def create_graph(graph_id):
    _required(graph_id, "graph_id")
    nodes, edges = (), ()
    return EvidenceDependencyGraph(graph_id, nodes, edges,
                                   _digest(graph_payload(graph_id, nodes, edges)))


def validate_graph(graph):
    if not isinstance(graph, EvidenceDependencyGraph):
        raise ValueError("EvidenceDependencyGraph required")
    _required(graph.graph_id, "graph_id")
    node_ids, edge_ids = set(), set()
    nodes = {x.node_id: x for x in graph.nodes}
    if len(nodes) != len(graph.nodes):
        raise ValueError("duplicate canonical node_id")
    for node in graph.nodes:
        node.validate()
    for edge in graph.edges:
        if edge.edge_id in edge_ids:
            raise ValueError("duplicate edge_id")
        edge_ids.add(edge.edge_id)
        edge.validate(nodes)
    if graph.graph_sha256 != _digest(graph_payload(graph.graph_id, graph.nodes, graph.edges)):
        raise ValueError("graph digest mismatch")


def add_node(graph, node):
    validate_graph(graph)
    node.validate()
    if any(x.node_id == node.node_id for x in graph.nodes):
        raise ValueError("duplicate canonical node_id")
    nodes = graph.nodes + (node,)
    result = EvidenceDependencyGraph(graph.graph_id, nodes, graph.edges,
                                     _digest(graph_payload(graph.graph_id, nodes, graph.edges)))
    validate_graph(result)
    return result


def add_edge(graph, edge):
    validate_graph(graph)
    if any(x.edge_id == edge.edge_id for x in graph.edges):
        raise ValueError("duplicate edge_id")
    edge.validate({x.node_id: x for x in graph.nodes})
    edges = graph.edges + (edge,)
    result = EvidenceDependencyGraph(graph.graph_id, graph.nodes, edges,
                                     _digest(graph_payload(graph.graph_id, graph.nodes, edges)))
    validate_graph(result)
    return result


def _cycles(nodes, edges):
    adjacency = {n.node_id: [] for n in nodes}
    for edge in edges:
        if edge.relation == "DEPENDS_ON" and edge.source_id in adjacency and edge.target_id in adjacency:
            adjacency[edge.source_id].append(edge.target_id)
    visiting, visited, found = set(), set(), set()

    def visit(node, path):
        if node in visiting:
            cycle = path[path.index(node):] + [node]
            rotations = [tuple(cycle[i:-1] + cycle[:i] + [cycle[i]]) for i in range(len(cycle)-1)]
            found.add(min(rotations))
            return
        if node in visited:
            return
        visiting.add(node)
        for child in sorted(adjacency[node]):
            visit(child, path + [child])
        visiting.remove(node)
        visited.add(node)

    for node in sorted(adjacency):
        visit(node, [node])
    return tuple(sorted(found))


def assess_graph(graph, current_bindings=None):
    """Assess graph integrity; current_bindings maps problem_id to a four-field tuple.

    Tuple order: statement_id, statement_version, statement_sha256, source_sha256.
    """
    validate_graph(graph)
    current_bindings = current_bindings or {}
    nodes = {x.node_id: x for x in graph.nodes}
    dangling = tuple(sorted(e.edge_id for e in graph.edges
                            if e.source_id not in nodes or e.target_id not in nodes))
    stale = []
    for node in graph.nodes:
        current = current_bindings.get(node.problem_id)
        if current and current != (node.statement_id, node.statement_version,
                                   node.statement_sha256, node.source_sha256):
            stale.append(node.node_id)
    transfers = [e for e in graph.edges if e.relation == "POTENTIALLY_TRANSFERABLE"]
    unreviewed = tuple(sorted(e.edge_id for e in transfers if e.review_status == "UNREVIEWED"))
    rejected = tuple(sorted(e.edge_id for e in transfers if e.review_status == "REJECTED"))
    conflicts = tuple(sorted(e.edge_id for e in graph.edges if e.relation == "CONTRADICTS"))
    blocked = set(stale)
    for edge in graph.edges:
        if edge.edge_id in dangling or edge.relation == "CONTRADICTS":
            if edge.source_id in nodes:
                blocked.add(edge.source_id)
            if edge.target_id in nodes:
                blocked.add(edge.target_id)
        if edge.relation == "DEPENDS_ON" and (edge.source_id not in nodes or edge.target_id not in nodes):
            if edge.source_id in nodes:
                blocked.add(edge.source_id)
    dependencies = [e for e in graph.edges if e.relation == "DEPENDS_ON"]
    dependency_coverage = (sum(e.source_id in nodes and e.target_id in nodes for e in dependencies)
                           / len(dependencies)) if dependencies else 1.0
    pairs = set()
    for edge in transfers:
        source, target = nodes.get(edge.source_id), nodes.get(edge.target_id)
        if source and target:
            pairs.add(tuple(sorted((source.problem_id, target.problem_id))))
    provisional = GraphAssessment(
        graph.graph_id, graph.graph_sha256, len(graph.nodes), len(graph.edges), dangling,
        _cycles(graph.nodes, graph.edges), tuple(sorted(stale)),
        tuple(sorted(e.edge_id for e in transfers)), unreviewed, rejected, conflicts,
        tuple(sorted(blocked)), tuple(sorted(pairs)), dependency_coverage)
    return GraphAssessment(**{**asdict(provisional),
                              "assessment_sha256": _digest(asdict(provisional))})


def validate_assessment(assessment):
    if assessment.proof_validity != "NOT_VERIFIED" or assessment.theorem_resolution != "NOT_ASSESSED" or assessment.claim_state_mutated:
        raise ValueError("assessment cannot promote proof status or mutate claim state")
    payload = asdict(assessment)
    payload["assessment_sha256"] = ""
    if assessment.assessment_sha256 != _digest(payload):
        raise ValueError("assessment digest mismatch")
