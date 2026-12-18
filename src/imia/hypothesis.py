"""Bounded hypothesis templates. Outputs are proposals, never findings."""
def generate_hypotheses(gap_report, limit=10):
    if limit < 0:
        raise ValueError("limit must be non-negative")
    result = []
    for node in gap_report["topology"]["missing_nodes"]:
        result.append({
            "id": f"H-NODE-{node}",
            "statement": f"Investigate whether entity '{node}' is absent from the observed model.",
            "basis": {"gap_type": "missing_node", "entity_id": node},
            "status": "proposed",
            "required_test": "Domain-expert review and source-backed observation.",
        })
    for source, target, relation, directed in gap_report["topology"]["missing_edges"]:
        result.append({
            "id": f"H-EDGE-{source}-{relation}-{target}",
            "statement": f"Test whether relation '{relation}' connects '{source}' to '{target}'.",
            "basis": {"gap_type": "missing_edge",
                      "edge": [source, target, relation, directed]},
            "status": "proposed",
            "required_test": "Independent domain-specific empirical or formal test.",
        })
    return result[:limit]
