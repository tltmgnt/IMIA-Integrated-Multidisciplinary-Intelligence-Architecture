import pytest
from imia.proof_graph_reconciliation import reconcile, _hash


def record():
    p = {"schema": "imia.lean-selected-proof-graph/1.0", "root": "Root",
         "source_sha256": "a" * 64, "audit_sha256": "b" * 64,
         "dependencies": {"Root": ["A"], "A": []}}
    p["evidence_sha256"] = _hash(p)
    return p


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
