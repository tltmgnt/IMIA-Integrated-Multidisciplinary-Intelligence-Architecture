import sqlite3

import pytest

from m59_evidence_provenance_graph import (
    EvidenceProvenanceGraph, ProvenanceError,
)


def seed(graph):
    graph.add_node("session-1", "SESSION", metadata={"project": "IMIA"})
    graph.add_node("claim-1", "CLAIM", session_id="session-1",
                   metadata={"statement": "candidate claim"})
    graph.add_node("experiment-1", "EXPERIMENT", session_id="session-1")
    graph.add_node("artifact-1", "ARTIFACT", session_id="session-1",
                   metadata={"sha256": "abc"})
    graph.add_node("review-1", "REVIEW", session_id="session-1")
    graph.add_edge("claim-1", "experiment-1", "GENERATED")
    graph.add_edge("experiment-1", "artifact-1", "GENERATED")
    graph.add_edge("artifact-1", "review-1", "REVIEWED")


def test_graph_persists_and_exports_deterministically(tmp_path):
    path = tmp_path / "provenance.sqlite"
    graph = EvidenceProvenanceGraph(path)
    seed(graph)
    expected = graph.snapshot()
    assert graph.verify()
    graph.close()

    reopened = EvidenceProvenanceGraph(path)
    assert reopened.snapshot() == expected
    assert reopened.lineage("review-1") == (
        "artifact-1", "experiment-1", "claim-1"
    )
    assert reopened.lineage("claim-1", "descendants") == (
        "experiment-1", "artifact-1", "review-1"
    )
    reopened.close()


def test_cross_session_lineage(tmp_path):
    graph = EvidenceProvenanceGraph(tmp_path / "sessions.sqlite")
    graph.add_node("s1", "SESSION")
    graph.add_node("s2", "SESSION")
    graph.add_node("artifact", "ARTIFACT", session_id="s1")
    graph.add_node("claim", "CLAIM", session_id="s2")
    graph.add_edge("artifact", "claim", "DERIVED_FROM")
    assert graph.session_nodes("s1") == ("artifact",)
    assert graph.cross_session_links() == ({
        "source": "artifact", "target": "claim", "kind": "DERIVED_FROM",
        "source_session": "s1", "target_session": "s2",
    },)
    graph.close()


def test_cycles_and_missing_endpoints_are_rejected(tmp_path):
    graph = EvidenceProvenanceGraph(tmp_path / "dag.sqlite")
    graph.add_node("a", "CLAIM")
    graph.add_node("b", "EXPERIMENT")
    graph.add_edge("a", "b", "GENERATED")
    with pytest.raises(ProvenanceError, match="cycle"):
        graph.add_edge("b", "a", "SUPPORTS")
    with pytest.raises(ProvenanceError, match="endpoints"):
        graph.add_edge("a", "missing", "SUPPORTS")
    graph.close()


def test_session_must_exist_and_be_a_session_node(tmp_path):
    graph = EvidenceProvenanceGraph(tmp_path / "session-check.sqlite")
    with pytest.raises(ProvenanceError, match="SESSION"):
        graph.add_node("orphan", "ARTIFACT", session_id="unknown")
    graph.add_node("not-session", "CLAIM")
    with pytest.raises(ProvenanceError, match="SESSION"):
        graph.add_node("bad", "ARTIFACT", session_id="not-session")
    graph.close()


def test_records_are_immutable(tmp_path):
    graph = EvidenceProvenanceGraph(tmp_path / "immutable.sqlite")
    seed(graph)
    with pytest.raises(sqlite3.IntegrityError):
        graph._db.execute("UPDATE provenance_nodes SET kind='DECISION' WHERE node_id='claim-1'")
    with pytest.raises(sqlite3.IntegrityError):
        graph._db.execute("DELETE FROM provenance_edges WHERE source_id='claim-1'")
    graph.close()


def test_metadata_must_be_json_and_unknown_kind_rejected(tmp_path):
    graph = EvidenceProvenanceGraph(tmp_path / "metadata.sqlite")
    with pytest.raises(ProvenanceError):
        graph.add_node("bad", "CLAIM", metadata={"not_json": object()})
    with pytest.raises(ProvenanceError):
        graph.add_node("bad-kind", "MAGIC")
    graph.close()
