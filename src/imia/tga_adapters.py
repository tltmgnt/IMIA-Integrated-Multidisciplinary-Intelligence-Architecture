"""Explicit adapters from recursive TGA states to the versioned envelope.

TopologyState stores undirected endpoint pairs and string-valued constraint/evidence
maps. It has no edge relation labels or evidence provenance. This adapter requires
a caller-supplied relation label, retains evidence labels as explicit unknowns,
and reports that conversion is not lossless.
"""
from __future__ import annotations

import hashlib
import json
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
        "losses": [],
        "representational_notes": [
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


def scientific_system_to_envelope(
    system: Any, *, revision: int = 0
) -> dict[str, Any]:
    """Convert a validated TIC ScientificSystem while preserving typed graph data.

    Node kind/label/domain/attributes and edge direction/relation/attributes are
    retained. Constraint descriptions and statuses are retained as structured
    values. Observations and assumptions are recorded as unknowns because this
    state contract has no observation/assumption fields.
    """
    from .contracts import ScientificSystem

    if not isinstance(system, ScientificSystem):
        raise TypeError("system must be a ScientificSystem")
    if isinstance(revision, bool) or not isinstance(revision, int) or revision < 0:
        raise ValueError("revision must be a non-negative integer")
    errors = system.validate()
    if errors:
        raise ValueError("invalid ScientificSystem: " + "; ".join(errors))

    nodes = [
        {
            "id": node.id,
            "type": node.kind,
            "attributes": {
                "label": node.label,
                "domain": node.domain,
                "source_attributes": dict(node.attributes),
            },
        }
        for node in system.nodes
    ]
    edges = [
        {
            "source": edge.source,
            "target": edge.target,
            "relation": edge.relation,
            "directed": edge.directed,
        }
        for edge in system.edges
    ]
    snapshot_json = json.dumps(
        system.to_dict(), sort_keys=True, ensure_ascii=False, allow_nan=False
    )
    snapshot_digest = hashlib.sha256(snapshot_json.encode("utf-8")).hexdigest()
    unknowns = [
        {
            "subject": "source-scientific-system:v1",
            "reason": "Canonical JSON source snapshot: " + snapshot_json,
        },
        {
            "subject": "source-scientific-system-sha256:v1",
            "reason": "SHA-256 of canonical source snapshot: " + snapshot_digest,
        },
    ]
    unknowns.extend(
        {
            "subject": f"edge-attributes:{index}",
            "reason": "Source edge attributes retained verbatim: "
            + json.dumps(edge.attributes, sort_keys=True, ensure_ascii=False, allow_nan=False),
        }
        for index, edge in enumerate(system.edges)
        if edge.attributes
    )
    unknowns.extend(
        {
            "subject": f"observation:{index}",
            "reason": "Source ScientificSystem observation retained verbatim: "
            + json.dumps(
                observation, sort_keys=True, ensure_ascii=False, allow_nan=False
            ),
        }
        for index, observation in enumerate(system.observations)
    )
    unknowns.extend(
        {
            "subject": f"assumption:{index}",
            "reason": "Source ScientificSystem assumption retained verbatim: " + assumption,
        }
        for index, assumption in enumerate(system.assumptions)
    )
    envelope = {
        "schema": STATE_SCHEMA,
        "state_id": system.system_id,
        "revision": revision,
        "nodes": nodes,
        "edges": edges,
        "constraints": {
            item.id: {"description": item.description, "status": item.status}
            for item in system.constraints
        },
        "evidence": [],
        "unknowns": unknowns,
    }
    errors = validate_state_envelope(envelope)
    if errors:
        raise ValueError("adapted state envelope is invalid: " + "; ".join(errors))
    return {
        "schema": "imia.tga.adapter-result.v1",
        "source_schema": f"imia.ScientificSystem/{system.schema_version}",
        "target_schema": STATE_SCHEMA,
        "status": "ADAPTED_WITH_EXPLICIT_MAPPINGS",
        "lossless": True,
        "losses": [],
        "representational_notes": [
            (
                "Edge attributes, observations, and assumptions are retained as unknown records; "
                "their source field types are not independently addressable in the target schema."
            ),
            (
                "ScientificSystem metadata and presentation-only system title/domain are not "
                "represented as first-class target fields."
            ),
            "No evidence references are inferred from observations or assumptions.",
        ],
        "mapping_decisions": {
            "node_identity": "Node.id preserved",
            "node_type": "Node.kind mapped to envelope node.type",
            "node_attributes": "label and domain retained with source attributes",
            "edge_identity": "source, target, relation, and directed preserved exactly; attributes retained as unknowns",
            "constraints": "description and status preserved as structured values",
            "evidence": "empty; no evidence provenance is inferred",
            "observations_assumptions": "retained as explicit unknown records",
        },
        "envelope": envelope,
    }


def analyze_tic_with_canonical_gaps(
    observed: Any, target: Any, *, observed_revision: int = 0,
    target_revision: int = 0, **analysis_options: Any
) -> dict[str, Any]:
    """Run the existing TIC analysis and attach state-bound canonical gap IDs.

    Original TIC display IDs remain available as source_gap_id. Canonical IDs
    bind kind/subject to the exact observed and target envelope digests.
    """
    from .tga_contracts import canonical_gap_id, state_digest
    from .tic import analyze_topological_gaps

    observed_result = scientific_system_to_envelope(observed, revision=observed_revision)
    target_result = scientific_system_to_envelope(target, revision=target_revision)
    observed_envelope = observed_result["envelope"]
    target_envelope = target_result["envelope"]
    observed_digest = state_digest(observed_envelope)
    target_digest = state_digest(target_envelope)
    report = analyze_topological_gaps(observed, target, **analysis_options)

    adapted_gaps = []
    for gap in report["gaps"]:
        adapted = dict(gap)
        adapted["source_gap_id"] = gap["id"]
        adapted["id"] = canonical_gap_id(
            gap["kind"], gap["subject"], observed_digest, target_digest
        )
        adapted_gaps.append(adapted)

    return {
        "schema": "imia.tga.typed-tic-report.v1",
        "metric": report["metric"],
        "score": report["score"],
        "score_scale": report["score_scale"],
        "weights": report["weights"],
        "components": report["components"],
        "coverage": report["coverage"],
        "gaps": adapted_gaps,
        "topology": report["topology"],
        "interpretation": report["interpretation"],
        "scientific_truth_established": False,
        "state_bindings": {
            "observed_state_id": observed_envelope["state_id"],
            "observed_revision": observed_envelope["revision"],
            "observed_digest": observed_digest,
            "target_state_id": target_envelope["state_id"],
            "target_revision": target_envelope["revision"],
            "target_digest": target_digest,
        },
        "adapters": {
            "observed": observed_result,
            "target": target_result,
        },
        "assurance_boundary": (
            "Canonical IDs provide deterministic identity bound to the supplied state "
            "representations; they do not authenticate source data, calibrate the TIC "
            "score, establish causal validity, or prove scientific truth."
        ),
    }


def envelope_to_scientific_system(envelope: Any) -> Any:
    """Reconstruct a ScientificSystem from its retained canonical snapshot."""
    from .contracts import ScientificSystem

    errors = validate_state_envelope(envelope)
    if errors:
        raise ValueError("invalid state envelope: " + "; ".join(errors))
    prefix = "Canonical JSON source snapshot: "
    snapshots = [
        item["reason"][len(prefix):]
        for item in envelope["unknowns"]
        if item["subject"] == "source-scientific-system:v1"
        and item["reason"].startswith(prefix)
    ]
    digest_prefix = "SHA-256 of canonical source snapshot: "
    snapshot_digests = [
        item["reason"][len(digest_prefix):]
        for item in envelope["unknowns"]
        if item["subject"] == "source-scientific-system-sha256:v1"
        and item["reason"].startswith(digest_prefix)
    ]
    if len(snapshots) != 1:
        raise ValueError("envelope must contain exactly one source ScientificSystem snapshot")
    if len(snapshot_digests) != 1:
        raise ValueError("envelope must contain exactly one source snapshot digest")
    actual_digest = hashlib.sha256(snapshots[0].encode("utf-8")).hexdigest()
    if snapshot_digests[0] != actual_digest:
        raise ValueError("source snapshot digest mismatch")
    try:
        system = ScientificSystem.from_dict(json.loads(snapshots[0]))
    except (TypeError, ValueError, KeyError) as exc:
        raise ValueError("source ScientificSystem snapshot is invalid") from exc
    source_errors = system.validate()
    if source_errors:
        raise ValueError("source ScientificSystem snapshot fails validation: " + "; ".join(source_errors))
    if system.system_id != envelope["state_id"]:
        raise ValueError("snapshot system_id does not match envelope state_id")

    # A retained snapshot is reversible data, not an authority that may
    # silently disagree with the envelope's visible structured projection.
    expected_envelope = scientific_system_to_envelope(
        system, revision=envelope["revision"]
    )["envelope"]
    if expected_envelope != dict(envelope):
        raise ValueError(
            "source snapshot and structured envelope projection disagree"
        )
    return system
