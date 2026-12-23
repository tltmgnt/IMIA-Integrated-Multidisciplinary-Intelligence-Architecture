"""Regression tests for M60 controlled evidence reproduction."""
import hashlib
import sqlite3

import pytest

from m60_evidence_reproduction_engine import (
    EvidenceReproductionEngine, ReproductionError,
)
from m59_evidence_provenance_graph import EvidenceProvenanceGraph
from m55_attestation import manifest_id


def make_manifest(input_bytes=b"input", output_bytes=b"expected"):
    return {
        "claim": "claim-1", "scope": "unit-test",
        "input_digest": hashlib.sha256(input_bytes).hexdigest(),
        "expected_output_digest": hashlib.sha256(output_bytes).hexdigest(),
    }


def test_matching_replicates_are_persisted_and_reconstructed(tmp_path):
    path = tmp_path / "runs.sqlite"
    manifest = make_manifest()
    with EvidenceReproductionEngine(path) as engine:
        report = engine.reproduce(manifest, b"input", lambda data, _: b"expected")
        assert report.status == "MATCHED_CANDIDATE"
        assert report.recommendation == "SUBMIT_FOR_INDEPENDENT_REVIEW"
        assert [r.status for r in report.records] == ["MATCH", "MATCH"]
    with EvidenceReproductionEngine(path) as reopened:
        assert len(reopened.history("claim-1")) == 2
        assert reopened.history("claim-1")[0].output_digest == manifest["expected_output_digest"]


def test_mismatch_never_recommends_promotion(tmp_path):
    with EvidenceReproductionEngine(tmp_path / "runs.sqlite") as engine:
        report = engine.reproduce(make_manifest(), b"input", lambda *_: b"wrong")
    assert report.status == "MISMATCHED"
    assert report.recommendation == "DO_NOT_PROMOTE"


def test_executor_failure_is_recorded(tmp_path):
    def fail(*_):
        raise RuntimeError("controlled failure")
    with EvidenceReproductionEngine(tmp_path / "runs.sqlite") as engine:
        report = engine.reproduce(make_manifest(), b"input", fail, replicates=1)
    assert report.status == "FAILED"
    assert "RuntimeError" in report.records[0].detail


def test_input_digest_mismatch_rejected_without_execution(tmp_path):
    with EvidenceReproductionEngine(tmp_path / "runs.sqlite") as engine:
        with pytest.raises(ReproductionError):
            engine.reproduce(make_manifest(), b"altered", lambda *_: b"expected")
        assert engine.history("claim-1") == ()


def test_provenance_graph_records_experiment_and_output(tmp_path):
    with EvidenceProvenanceGraph(tmp_path / "graph.sqlite") as graph:
        graph.add_node("session-1", "SESSION")
        with EvidenceReproductionEngine(tmp_path / "runs.sqlite") as engine:
            report = engine.reproduce(
                make_manifest(), b"input", lambda *_: b"expected",
                provenance=graph, session_id="session-1", replicates=1,
            )
        assert report.status == "MATCHED_CANDIDATE"
        snapshot = graph.snapshot()
        assert sum(n["kind"] == "EXPERIMENT" for n in snapshot["nodes"]) == 1
        assert sum(n["kind"] == "ARTIFACT" for n in snapshot["nodes"]) == 1
        assert len(snapshot["edges"]) == 1
        assert graph.verify()


def test_history_is_append_only(tmp_path):
    path = tmp_path / "runs.sqlite"
    with EvidenceReproductionEngine(path) as engine:
        engine.reproduce(make_manifest(), b"input", lambda *_: b"expected", replicates=1)
    db = sqlite3.connect(path)
    with pytest.raises(sqlite3.IntegrityError):
        db.execute("DELETE FROM reproduction_runs")
    db.close()


def test_registry_status_is_observed_not_promoted(tmp_path):
    class Registry:
        def status(self, claim_id):
            return "UNDER_REVIEW"
    with EvidenceReproductionEngine(tmp_path / "runs.sqlite") as engine:
        report = engine.reproduce(
            make_manifest(), b"input", lambda *_: b"expected",
            replicates=1, registry=Registry(),
        )
    assert report.registry_status == "UNDER_REVIEW"
