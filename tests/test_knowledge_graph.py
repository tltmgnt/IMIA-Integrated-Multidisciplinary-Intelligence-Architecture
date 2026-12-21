import json

import pytest

from imia.knowledge_graph import ScientificKnowledgeGraph


def sample_graph():
    graph = ScientificKnowledgeGraph()
    graph.add_node("src:paper", "source", "Published paper")
    graph.add_node("ev:1", "evidence", "Table 2")
    graph.add_node("claim:1", "claim", "Claim A")
    graph.add_node("exp:1", "experiment", "Replication")
    graph.add_node("result:1", "result", "Measured result")
    graph.add_node("verify:1", "verification", "Independent review")
    graph.add_edge("src:paper", "ev:1", "provides")
    graph.add_edge("ev:1", "claim:1", "supports")
    graph.add_edge("exp:1", "result:1", "produces")
    graph.add_edge("verify:1", "claim:1", "validates")
    graph.add_edge("result:1", "claim:1", "derived_from")
    return graph


def test_trace_claim_returns_full_upstream_provenance():
    graph = sample_graph()
    trace = graph.trace_claim("claim:1")
    assert [n["node_id"] for n in trace["nodes"]] == [
        "claim:1", "ev:1", "exp:1", "result:1", "src:paper", "verify:1"
    ]
    assert {e["relation"] for e in trace["edges"]} == {
        "provides", "supports", "validates", "derived_from", "produces"
    }


def test_traversal_is_cycle_safe_and_deterministic():
    graph = sample_graph()
    graph.add_edge("claim:1", "ev:1", "derived_from")
    assert graph.upstream("claim:1") == ["ev:1", "exp:1", "result:1", "src:paper", "verify:1"]
    assert graph.downstream("src:paper") == ["claim:1", "ev:1"]


def test_paths_are_bounded_and_simple():
    graph = sample_graph()
    assert graph.paths("src:paper", "claim:1") == [["src:paper", "ev:1", "claim:1"]]
    with pytest.raises(ValueError):
        graph.paths("src:paper", "claim:1", max_paths=0)


def test_rejects_invalid_nodes_edges_and_duplicate_ids():
    graph = ScientificKnowledgeGraph()
    graph.add_node("s", "source", "Source")
    graph.add_node("c", "claim", "Claim")
    with pytest.raises(ValueError):
        graph.add_node("s", "source", "Duplicate")
    with pytest.raises(ValueError):
        graph.add_edge("s", "c", "supports")
    with pytest.raises(ValueError):
        graph.add_edge("s", "missing", "provides")
    with pytest.raises(ValueError):
        graph.add_edge("s", "s", "derived_from")


def test_round_trip_snapshot(tmp_path):
    graph = sample_graph()
    path = tmp_path / "graph.json"
    graph.save(path)
    loaded = ScientificKnowledgeGraph.from_dict(json.loads(path.read_text()))
    assert loaded.to_dict() == graph.to_dict()


def test_audit_bundle_import_builds_traceability():
    bundle = {
        "schema_version": 1, "claim_id": "C1", "statement": "Claim",
        "author": "A", "reviewer": "B", "rationale": "Reviewed",
        "decision": "supported",
        "records": [{
            "evidence_id": "E1", "source_id": "S1", "description": "Dataset",
            "locator": "doi:example", "source_version": "v1"
        }],
        "assessments": [{
            "evidence_id": "E1", "reviewer": "B", "relation": "supports",
            "rationale": "Consistent"
        }]
    }
    graph = ScientificKnowledgeGraph.from_audit_bundle(bundle)
    trace = graph.trace_claim("claim:C1")
    assert {n["node_type"] for n in trace["nodes"]} == {
        "source", "evidence", "claim", "verification"
    }
    assert any(e["relation"] == "supports" for e in trace["edges"])
