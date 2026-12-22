import hashlib
import json
import pytest
from imia.proof_review import record_review, review_applies


def package():
    payload = {"schema": "imia.proof-handoff.v1", "candidate_proof": "example"}
    raw = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    return {"payload": payload, "sha256": hashlib.sha256(raw.encode()).hexdigest()}


def review(p, **kw):
    args = dict(reviewer="reviewer", author="author", decision="ACCEPTED",
                rationale="Checked steps", evidence=["review notes"])
    args.update(kw)
    return record_review(p, **args)


def test_acceptance_bound_to_package():
    p = package()
    result = review(p)
    assert review_applies(p, result)
    p["payload"]["candidate_proof"] = "changed"
    assert not review_applies(p, result)
    with pytest.raises(ValueError):
        review(p)


@pytest.mark.parametrize("kw", [
    {"reviewer": " AUTHOR "}, {"evidence": []}, {"objections": ["gap"]},
    {"decision": "REJECTED"}, {"decision": "FURTHER_TESTING"},
    {"decision": "PROVED"}, {"rationale": " "}
])
def test_invalid_decisions(kw):
    with pytest.raises(ValueError):
        review(package(), **kw)


@pytest.mark.parametrize("decision", ["REJECTED", "FURTHER_TESTING"])
def test_objection_decisions(decision):
    result = review(package(), decision=decision, objections=["Missing lemma"])
    assert result["decision"] == decision
    assert result["proof_validity"] == "NOT_ASSESSED"
