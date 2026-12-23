"""Synthetic reconciliation tests; no Lean invocation."""
import hashlib
import json
import pytest
from imia.proof_graph_reconciliation import reconcile


def evidence(graph):
    p = {"schema": "imia.lean-selected-proof-graph/1.0", "root": "Root",
         "source_sha256": "a" * 64, "audit_sha256": "b" * 64,
         "dependencies": graph, "claim_promoted": False,
         "logical_necessity_proven": False}
    p["evidence_sha256"] = hashlib.sha256(json.dumps(
        p, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
        allow_nan=False).encode()).hexdigest()
    return p


def test_match():
    g = {"Root": ["A"], "A": []}
    r = reconcile(declared=g, extracted=evidence(g))
    assert r["status"] == "MATCH"
    assert not r["logical_necessity_proven"]
    assert not r["claim_promoted"]


def test_differences():
    r = reconcile(declared={"Root": ["A"], "A": [], "B": []},
                  extracted=evidence({"Root": ["B"], "A": [], "B": []}))
    assert r["status"] == "REVIEW_REQUIRED"
    assert r["declared_not_observed"] == [{"source": "Root", "target": "A"}]
    assert r["observed_not_declared"] == [{"source": "Root", "target": "B"}]


def test_tamper():
    e = evidence({"Root": []})
    e["dependencies"]["Root"].append("Root")
    with pytest.raises(ValueError, match="digest"):
        reconcile(declared={"Root": []}, extracted=e)


def test_node_mismatch():
    with pytest.raises(ValueError, match="node sets"):
        reconcile(declared={"Root": []}, extracted=evidence({"Root": ["A"], "A": []}))


def test_necessity_rejected():
    e = evidence({"Root": []})
    e.pop("evidence_sha256")
    e["logical_necessity_proven"] = True
    e["evidence_sha256"] = hashlib.sha256(json.dumps(
        e, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
        allow_nan=False).encode()).hexdigest()
    with pytest.raises(ValueError, match="assurance"):
        reconcile(declared={"Root": []}, extracted=e)

def test_unreachable_cycle_rejected():
    graph = {"Root": [], "A": ["B"], "B": ["A"]}
    with pytest.raises(ValueError, match="cycle"):
        reconcile(declared=graph, extracted=evidence(graph))
def record():
    return evidence({"Root": ["A"], "A": []})


def test_reconciliation():
    r = reconcile({"Root": [], "A": ["Root"]}, record())
    assert r["declared_only"] == [("A", "Root")]
    assert r["extracted_only"] == [("Root", "A")]
    assert not r["logical_necessity_proven"]
    assert r["removal_experiments"] == "not_run"


def test_matching():
    r = reconcile({"Root": ["A"], "A": []}, record())
    assert r["matching"] == [("Root", "A")]


def test_tampering():
    p = record()
    p["dependencies"]["Root"] = []
    with pytest.raises(ValueError):
        reconcile({"Root": [], "A": []}, p)


def test_scope_mismatch():
    with pytest.raises(ValueError):
        reconcile({"Root": []}, record())


def test_duplicate():
    with pytest.raises(ValueError):
        reconcile({"Root": ["A", "A"], "A": []}, record())


@pytest.mark.parametrize("field", ["source_sha256", "audit_sha256"])
def test_missing_provenance(field):
    p = record()
    p.pop("evidence_sha256")
    p.pop(field)
    p["evidence_sha256"] = hashlib.sha256(json.dumps(
        p, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
        allow_nan=False).encode()).hexdigest()
    with pytest.raises(ValueError, match="provenance"):
        reconcile({"Root": ["A"], "A": []}, p)
