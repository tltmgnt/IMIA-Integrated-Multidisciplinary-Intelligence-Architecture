"""Typed graph comparison utilities."""
def edge_key(edge):
    return (edge.source, edge.target, edge.relation, edge.directed)

def compare_topology(observed, target):
    observed_nodes = {n.id for n in observed.nodes}
    target_nodes = {n.id for n in target.nodes}
    observed_edges = {edge_key(e) for e in observed.edges}
    target_edges = {edge_key(e) for e in target.edges}
    return {
        "missing_nodes": sorted(target_nodes - observed_nodes),
        "unexpected_nodes": sorted(observed_nodes - target_nodes),
        "missing_edges": [list(x) for x in sorted(target_edges - observed_edges)],
        "unexpected_edges": [list(x) for x in sorted(observed_edges - target_edges)],
        "observed_node_count": len(observed_nodes), "target_node_count": len(target_nodes),
        "observed_edge_count": len(observed_edges), "target_edge_count": len(target_edges),
    }
