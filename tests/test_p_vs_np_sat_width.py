import pytest

from imia.p_vs_np_sat_structure import CNF
from imia.p_vs_np_sat_width import (
    descriptor_collision_witness,
    exact_treewidth,
    incidence_adjacency,
    primal_adjacency,
    reduction_stability_report,
    verify_elimination_order,
)


def test_exact_treewidth_on_basic_graphs_and_certificate_replay():
    assert exact_treewidth([]).width == 0
    edge = [{1}, {0}]
    result = exact_treewidth(edge)
    assert result.status == "EXACT"
    assert result.width == 1
    assert verify_elimination_order(edge, result.elimination_order, result.width)


def test_exact_treewidth_cycle_and_clique():
    cycle4 = [{1, 3}, {0, 2}, {1, 3}, {0, 2}]
    clique4 = [{1, 2, 3}, {0, 2, 3}, {0, 1, 3}, {0, 1, 2}]
    assert exact_treewidth(cycle4).width == 2
    assert exact_treewidth(clique4).width == 3


def test_treewidth_never_claims_exact_when_budget_or_size_limit_blocks_search():
    graph = [{1, 2, 3, 4}, {0, 2, 3}, {0, 1, 3}, {0, 1, 2}, {0}]
    limited = exact_treewidth(graph, node_budget=1)
    assert limited.status == "BUDGET_EXHAUSTED"
    assert limited.width is None
    assert verify_elimination_order(graph, limited.elimination_order, limited.upper_bound)

    oversized = exact_treewidth(graph, max_vertices=4)
    assert oversized.status == "NOT_ATTEMPTED"
    assert oversized.width is None


def test_graph_construction_retains_isolated_variables_and_incidence_clause_nodes():
    formula = CNF(4, ((1, -2),))
    assert len(primal_adjacency(formula)) == 4
    assert len(incidence_adjacency(formula)) == 5


def test_known_nonisomorphic_graphs_collide_under_v1_feature_fingerprint():
    witness = descriptor_collision_witness()
    assert witness["status"] == "CONSTRUCTED_COUNTEREXAMPLE"
    assert witness["descriptor_collision"] is True
    assert witness["fingerprint_a"] == witness["fingerprint_b"]
    assert witness["primal_treewidth_a"].status == "EXACT"
    assert witness["primal_treewidth_b"].status == "EXACT"


def test_reduction_stability_report_distinguishes_invariant_and_sensitive_changes():
    report = reduction_stability_report(CNF(3, ((1, -2), (2, 3))))
    assert report["variable_and_clause_renaming_preserves_fingerprint"] is True
    assert report["tautology_normalization_preserves_core_structure"] is True
    assert report["tautology_audit_changes_full_fingerprint"] is True
    assert report["duplicate_literal_normalization_preserves_core_structure"] is True
    assert report["duplicate_literal_audit_changes_full_fingerprint"] is True
    assert report["existential_unit_extension_preserves_sat"] is True
    assert report["existential_unit_extension_preserves_fingerprint"] is False


def test_graph_validation_rejects_asymmetric_and_invalid_graphs():
    with pytest.raises(ValueError, match="undirected"):
        exact_treewidth([{1}, set()])
    with pytest.raises(ValueError, match="self-loops"):
        exact_treewidth([{0}])
