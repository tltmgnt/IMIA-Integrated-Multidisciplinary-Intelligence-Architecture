"""Traceable competing hypotheses and experiment-design templates.

Structures research proposals from declared topology gaps. It does not invent
empirical observations, infer causal effects, execute experiments, or accept claims.
"""
from __future__ import annotations
from typing import Any, Mapping

_REQUIRED_PROTOCOL = ("measurement", "positive_prediction", "null_prediction",
    "falsification_criterion", "control", "sample_size_rationale", "preregistered")


def _text(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _gap_records(gap_report: Mapping[str, Any]) -> list[dict[str, Any]]:
    topology = gap_report.get("topology")
    if not isinstance(topology, Mapping):
        raise ValueError("gap_report.topology must be an object")
    nodes, edges = topology.get("missing_nodes", []), topology.get("missing_edges", [])
    if not isinstance(nodes, list) or not isinstance(edges, list):
        raise ValueError("missing_nodes and missing_edges must be lists")
    records = []
    for index, node in enumerate(nodes):
        if not _text(node):
            raise ValueError("missing node identifiers must be non-empty strings")
        records.append({"gap_id": f"NODE-{index + 1}", "gap_type": "missing_node",
            "target": {"entity_id": node},
            "question": f"Is entity '{node}' present in the target system?"})
    for index, edge in enumerate(edges):
        if not isinstance(edge, (list, tuple)) or len(edge) != 4:
            raise ValueError("each missing edge must contain source, target, relation, directed")
        source, target, relation, directed = edge
        if not all(_text(x) for x in (source, target, relation)) or type(directed) is not bool:
            raise ValueError("missing edge has invalid endpoint, relation, or direction")
        records.append({"gap_id": f"EDGE-{index + 1}", "gap_type": "missing_edge",
            "target": {"source": source, "target": target, "relation": relation,
                       "directed": directed},
            "question": f"Does relation '{relation}' connect '{source}' to '{target}'?"})
    return records


def _protocol_status(protocol: Any) -> tuple[str, list[str], dict[str, Any]]:
    if not isinstance(protocol, Mapping):
        return "TEMPLATE_ONLY", list(_REQUIRED_PROTOCOL), {}
    missing = []
    for field in _REQUIRED_PROTOCOL:
        value = protocol.get(field)
        valid = value is True if field == "preregistered" else _text(value)
        if not valid:
            missing.append(field)
    supplied = {field: protocol[field] for field in _REQUIRED_PROTOCOL if field in protocol}
    return ("READY_FOR_EXPERT_REVIEW" if not missing else "INCOMPLETE_PROTOCOL",
            missing, supplied)


def build_discovery_plans(gap_report: Mapping[str, Any], *,
                          protocol_by_gap: Mapping[str, Mapping[str, Any]] | None = None,
                          limit: int = 20) -> dict[str, Any]:
    """Create two-sided hypotheses and a falsifiable design template per declared gap.

    Protocol keys use deterministic gap IDs (NODE-1, EDGE-1, ...). A complete
    protocol is only ready for expert review, not scientific or ethical approval.
    """
    if not isinstance(gap_report, Mapping):
        raise ValueError("gap_report must be an object")
    if type(limit) is not int or not 0 <= limit <= 500:
        raise ValueError("limit must be an integer between 0 and 500")
    protocols = {} if protocol_by_gap is None else protocol_by_gap
    if not isinstance(protocols, Mapping):
        raise ValueError("protocol_by_gap must be an object")
    plans = []
    for gap in _gap_records(gap_report)[:limit]:
        status, missing, supplied = _protocol_status(protocols.get(gap["gap_id"]))
        gap_id = gap["gap_id"]
        plans.append({**gap, "hypotheses": [
            {"id": f"H-{gap_id}-PRESENT", "role": "alternative",
             "statement": gap["question"], "status": "PROPOSED"},
            {"id": f"H-{gap_id}-ABSENT", "role": "null",
             "statement": f"Do not assume the target described by {gap_id} exists.",
             "status": "PROPOSED"}],
            "experiment_design": {
                "status": status, "design_type": "presence_absence_discrimination",
                "measurement_protocol": supplied.get("measurement"),
                "positive_prediction": supplied.get("positive_prediction"),
                "null_prediction": supplied.get("null_prediction"),
                "falsification_criterion": supplied.get("falsification_criterion"),
                "control": supplied.get("control"),
                "sample_size_rationale": supplied.get("sample_size_rationale"),
                "preregistered": supplied.get("preregistered", False),
                "missing_required_fields": missing, "execution_status": "NOT_EXECUTED"}})
    return {"schema": "imia.hypothesis-experiment-plan/1.0",
        "source": "caller_supplied_topology_gap_report", "plan_count": len(plans),
        "plans": plans, "governance": {"scientific_acceptance": "NOT_EVALUATED",
        "evidence_created": False, "independent_review_required": True,
        "limitations": ["Hypotheses are proposals, not findings.",
            "Predictions are copied only from explicit caller-supplied protocol fields.",
            "Protocol completeness does not establish feasibility, power, ethics, or truth.",
            "No physical or computational experiment is executed by this engine."]}}
