import hashlib
import json
import pytest
from imia.counterfactual_assurance import classify


def seal(p):
    p["evidence_sha256"] = hashlib.sha256(json.dumps(
        p, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
        allow_nan=False).encode()).hexdigest()
    return p


def inputs():
    e = seal({"schema": "imia.proof-dependency-experiments/1.0",
              "graph": {"root": "R", "order": ["A", "R"], "graph_sha256": "a" * 64},
              "baseline": {"gate": "REVIEW_REQUIRED"},
              "experiments": [{"lemma": "A", "status": "VARIANT_BLOCKED",
                               "result": {"gate": "BLOCKED"}}],
              "logical_necessity_proven": False, "claim_promoted": False})
    r = seal({"schema": "imia.proof-graph-reconciliation/1.0",
              "root": "R", "declared_graph_sha256": "a" * 64, "status": "MATCH",
              "logical_necessity_proven": False, "claim_promoted": False})
    return e, r


def test_blocked_is_not_necessity():
    e, r = inputs()
    result = classify(e, r)
    assert result["outcomes"][0]["classification"] == "VARIANT_BLOCKED_CAUSE_UNRESOLVED"
    assert not result["logical_necessity_proven"]
    assert not result["claim_promoted"]


def test_tampering():
    e, r = inputs()
    e["baseline"]["gate"] = "BLOCKED"
    with pytest.raises(ValueError, match="digest"):
        classify(e, r)


def test_baseline_blocked():
    e, r = inputs()
    e.pop("evidence_sha256")
    e["baseline"]["gate"] = "BLOCKED"
    seal(e)
    assert classify(e, r)["outcomes"][0]["classification"] == "BASELINE_NOT_ACCEPTED"


def test_graph_mismatch():
    e, r = inputs()
    r.pop("evidence_sha256")
    r["declared_graph_sha256"] = "other"
    seal(r)
    with pytest.raises(ValueError, match="graph mismatch"):
        classify(e, r)


def test_accepted_variant():
    e, r = inputs()
    e.pop("evidence_sha256")
    e["experiments"][0].update(status="VARIANT_ACCEPTED_REVIEW_REQUIRED",
                               result={"gate": "REVIEW_REQUIRED"})
    seal(e)
    assert classify(e, r)["outcomes"][0]["classification"] == "VARIANT_ACCEPTED_REVIEW_REQUIRED"

def test_missing_graph_identity_rejected():
    e, r = inputs()
    e.pop("evidence_sha256")
    r.pop("evidence_sha256")
    e["graph"].pop("graph_sha256")
    r.pop("declared_graph_sha256")
    seal(e)
    seal(r)
    with pytest.raises(ValueError, match="graph mismatch"):
        classify(e, r)


def test_invalid_graph_order_rejected():
    e, r = inputs()
    e.pop("evidence_sha256")
    e["graph"]["order"] = ["A", "A"]
    seal(e)
    with pytest.raises(ValueError, match="graph order"):
        classify(e, r)
