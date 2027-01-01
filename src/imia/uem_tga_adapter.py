"""Projection of UEM search ledgers into the existing TGA-Ω graph contract."""
from __future__ import annotations

import json
from typing import Any

from imia.tga_omega import TopologyState
from imia.uem_scenario_engine import UEMSearchLedger


def to_tga_topology_state(ledger: UEMSearchLedger) -> TopologyState:
    """Project regions, candidates, dispositions and evidence into TGA nodes/edges.

    The projection is descriptive: TGA graph metrics do not establish causality,
    semantic correctness, or verification of the underlying evidence.
    """
    if not isinstance(ledger, UEMSearchLedger):
        raise TypeError("ledger must be a UEMSearchLedger")
    nodes: set[str] = set()
    edges: set[tuple[str, str]] = set()
    constraints: dict[str, str] = {}
    evidence: dict[str, str] = {}
    for region_id, region in sorted(ledger.regions.items()):
        region_node = f"uem-region:{region_id}"
        nodes.add(region_node)
        constraints[f"{region_node}:enumeration"] = (
            "COMPLETE" if region.get("enumeration_complete") else "PARTIAL"
        )
        constraints[f"{region_node}:total"] = str(region.get("total_candidates"))
        constraints[f"{region_node}:enumerated"] = str(region.get("enumerated_candidates"))
        constraints[f"{region_node}:unenumerated"] = str(region.get("unenumerated_candidates"))
        for candidate_id in region.get("candidate_ids", []):
            candidate = ledger.candidates.get(candidate_id)
            if candidate is None:
                continue
            candidate_node = f"uem-candidate:{candidate_id}"
            nodes.add(candidate_node)
            edges.add((region_node, candidate_node))
            constraints[f"{candidate_node}:status"] = candidate["search_status"]
            constraints[f"{candidate_node}:feasibility"] = candidate["feasibility"]
            evidence[f"{candidate_node}:references"] = json.dumps(
                candidate.get("evidence_refs", []), sort_keys=True
            )
    return TopologyState(
        nodes=tuple(sorted(nodes)),
        edges=tuple(sorted(edges)),
        constraints=constraints,
        evidence=evidence,
    )
