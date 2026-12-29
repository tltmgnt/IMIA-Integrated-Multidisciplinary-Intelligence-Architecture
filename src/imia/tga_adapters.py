"""Explicit adapters from recursive TGA states to the versioned envelope.

TopologyState stores undirected endpoint pairs and string-valued constraint/evidence
maps. It has no edge relation labels or evidence provenance. This adapter requires
a caller-supplied relation label, retains evidence labels as explicit unknowns,
and reports that conversion is not lossless.
"""
from __future__ import annotations

from typing import Any

from .tga_contracts import STATE_SCHEMA, validate_state_envelope


def topology_state_to_envelope(
    state: Any, *, state_id: str, revision: int, edge_relation: str
) -> dict[str, Any]:
    """Adapt a recursive TopologyState without silently inventing meaning.

    edge_relation is a caller-supplied mapping because TopologyState has no
    relation field. Edges remain undirected. Evidence values are not promoted
    to authenticated/linked evidence; original labels remain explicit unknowns.
    """
    from .tga_omega import TopologyState

    if not isinstance(state, TopologyState):
        raise TypeError("state must be a TopologyState")
    if not isinstance(edge_relation, str) or not edge_relation.strip():
        raise ValueError("edge_relation must be explicitly supplied and non-empty")
    if not isinstance(state_id, str) or not state_id.strip():
        raise ValueError("state_id must be a non-empty string")
    if isinstance(revision, bool) or not isinstance(revision, int) or revision < 0:
        raise ValueError("revision must be a non-negative integer")

    envelope = {
        "schema": STATE_SCHEMA,
        "state_id": state_id,
        "revision": revision,
        "nodes": [{"id": node} for node in state.nodes],
        "edges": [
            {
                "source": min(source, target),
                "target": max(source, target),
                "relation": edge_relation,
                "directed": False,
            }
            for source, target in state.edges
        ],
        "constraints": dict(state.constraints),
        "evidence": [
            {"ref": key, "status": "unknown"} for key in sorted(state.evidence)
        ],
        "unknowns": [
            {
                "subject": f"evidence:{key}",
                "reason": (
                    "Source TopologyState supplied an evidence label but no evidence "
                    f"provenance/authentication contract; original label={value!r}"
                ),
            }
            for key, value in sorted(state.evidence.items())
        ],
    }
    errors = validate_state_envelope(envelope)
    if errors:
        raise ValueError("adapted state envelope is invalid: " + "; ".join(errors))

    return {
        "schema": "imia.tga.adapter-result.v1",
        "source_schema": "recursive-tga.TopologyState",
        "target_schema": STATE_SCHEMA,
        "status": "ADAPTED_WITH_EXPLICIT_MAPPINGS",
        "lossless": False,
        "losses": [
            "TopologyState has no typed edge relation; edge_relation was supplied by caller.",
            "Evidence labels have no provenance/authentication contract and remain unknown.",
        ],
        "mapping_decisions": {
            "edge_relation": edge_relation,
            "edge_direction": "undirected (preserved from source model)",
            "constraints": "string values preserved without interpretation",
            "evidence": "reference keys retained; source labels preserved in unknown reasons",
        },
        "envelope": envelope,
    }
