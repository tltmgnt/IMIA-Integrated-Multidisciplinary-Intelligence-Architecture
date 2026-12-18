"""Transparent diagnostic gap score; not a universal scientific metric."""
from .topology import compare_topology

def analyze_gap(observed, target):
    topology = compare_topology(observed, target)
    n = len(topology["missing_nodes"]) / max(topology["target_node_count"], 1)
    e = len(topology["missing_edges"]) / max(topology["target_edge_count"], 1)
    actual = {c.id: c.status for c in observed.constraints}
    desired = {c.id: c.status for c in target.constraints}
    mismatches = sorted(k for k, v in desired.items() if actual.get(k) != v)
    c = len(mismatches) / max(len(desired), 1)
    return {
        "metric": "imia_reference_gap_score_v1",
        "score": round(0.4*n + 0.4*e + 0.2*c, 6),
        "components": {"missing_node_rate": round(n, 6),
                       "missing_edge_rate": round(e, 6),
                       "constraint_mismatch_rate": round(c, 6)},
        "constraint_mismatches": mismatches, "topology": topology,
        "interpretation": "Heuristic against the supplied target; not calibrated across domains.",
    }
