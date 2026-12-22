import unittest

from imia.cross_problem_evidence_intelligence import (
    EvidenceEdge, EvidenceNode, add_edge, add_node, assess_graph, create_graph,
    validate_assessment, validate_graph,
)


def node(node_id="n1", problem="riemann-hypothesis", kind="EVIDENCE"):
    return EvidenceNode(node_id, kind, problem, "statement-v1", 1,
                        "a" * 64, "b" * 64, "c" * 64, node_id)


class CrossProblemEvidenceIntelligenceTests(unittest.TestCase):
    def graph_with_two(self):
        graph = add_node(create_graph("g1"), node("a"))
        return add_node(graph, node("b", "p-vs-np"))

    def test_empty_graph_is_valid(self):
        validate_graph(create_graph("empty"))

    def test_add_node_and_deterministic_digest(self):
        g1 = add_node(create_graph("g"), node())
        g2 = add_node(create_graph("g"), node())
        self.assertEqual(g1.graph_sha256, g2.graph_sha256)

    def test_duplicate_node_rejected(self):
        graph = add_node(create_graph("g"), node())
        with self.assertRaisesRegex(ValueError, "duplicate"):
            add_node(graph, node())

    def test_invalid_statement_digest_rejected(self):
        bad = EvidenceNode("x", "EVIDENCE", "p", "s", 1, "bad", "b" * 64)
        with self.assertRaises(ValueError):
            bad.validate()

    def test_cross_problem_requires_transfer_edge(self):
        graph = self.graph_with_two()
        with self.assertRaisesRegex(ValueError, "explicit transfer"):
            add_edge(graph, EvidenceEdge("e", "a", "b", "SUPPORTS"))

    def test_transfer_requires_mapping_digest_and_starts_unreviewed(self):
        graph = self.graph_with_two()
        with self.assertRaisesRegex(ValueError, "mapping"):
            add_edge(graph, EvidenceEdge("e", "a", "b", "POTENTIALLY_TRANSFERABLE"))
        graph = add_edge(graph, EvidenceEdge("e", "a", "b",
            "POTENTIALLY_TRANSFERABLE", "d" * 64))
        report = assess_graph(graph)
        self.assertEqual(report.unreviewed_transfer_ids, ("e",))

    def test_transfer_proposal_does_not_create_proof_acceptance(self):
        graph = self.graph_with_two()
        graph = add_edge(graph, EvidenceEdge("e", "a", "b",
            "POTENTIALLY_TRANSFERABLE", "d" * 64, "ACCEPTED"))
        report = assess_graph(graph)
        self.assertEqual(report.proof_validity, "NOT_VERIFIED")
        self.assertEqual(report.theorem_resolution, "NOT_ASSESSED")
        self.assertFalse(report.claim_state_mutated)

    def test_dangling_dependency_is_reported_and_blocks_source(self):
        graph = add_edge(add_node(create_graph("g"), node()),
                         EvidenceEdge("dep", "n1", "missing", "DEPENDS_ON"))
        report = assess_graph(graph)
        self.assertEqual(report.dangling_edge_ids, ("dep",))
        self.assertIn("n1", report.blocked_node_ids)

    def test_dependency_cycle_detected(self):
        graph = add_node(create_graph("g"), node("a"))
        graph = add_node(graph, node("b"))
        graph = add_edge(graph, EvidenceEdge("ab", "a", "b", "DEPENDS_ON"))
        graph = add_edge(graph, EvidenceEdge("ba", "b", "a", "DEPENDS_ON"))
        self.assertTrue(assess_graph(graph).dependency_cycles)

    def test_stale_statement_binding_detected(self):
        graph = add_node(create_graph("g"), node())
        current = {"riemann-hypothesis": ("statement-v2", 2, "e" * 64, "f" * 64)}
        self.assertEqual(assess_graph(graph, current).stale_node_ids, ("n1",))

    def test_contradictions_remain_visible_and_block_nodes(self):
        graph = add_node(create_graph("g"), node("a"))
        graph = add_node(graph, node("b"))
        graph = add_edge(graph, EvidenceEdge("conflict", "a", "b", "CONTRADICTS"))
        report = assess_graph(graph)
        self.assertEqual(report.unresolved_conflict_edge_ids, ("conflict",))
        self.assertEqual(set(report.blocked_node_ids), {"a", "b"})

    def test_graph_tampering_rejected(self):
        graph = add_node(create_graph("g"), node())
        tampered = type(graph)(graph.graph_id, graph.nodes, graph.edges, "0" * 64)
        with self.assertRaisesRegex(ValueError, "digest"):
            validate_graph(tampered)

    def test_assessment_digest_and_proof_invariants(self):
        report = assess_graph(self.graph_with_two())
        validate_assessment(report)
        self.assertFalse(report.claim_state_mutated)
        self.assertEqual(report.proof_validity, "NOT_VERIFIED")
        self.assertEqual(report.theorem_resolution, "NOT_ASSESSED")


if __name__ == "__main__":
    unittest.main()
