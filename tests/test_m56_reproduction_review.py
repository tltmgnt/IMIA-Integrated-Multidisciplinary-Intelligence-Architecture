from dataclasses import replace
from m55_attestation import Run, digest, manifest_id
from m56_reproduction_review import Review, review_reproduction


def records():
    m = {"claim": "P implies P", "scope": "propositional",
         "input_digest": digest(b"input"), "expected_output_digest": digest(b"output")}
    a = Run(manifest_id(m), "a", "1", "operator-a", "env-a", "PASS", digest(b"output"))
    b = Run(manifest_id(m), "b", "1", "operator-b", "env-b", "PASS", digest(b"output"))
    review = Review(manifest_id(m), "reviewer", True, True, "APPROVE")
    return m, [a, b], review


def test_review_requires_evidence():
    m, runs, r = records()
    assert review_reproduction(m, runs, r) == "REVIEWED_CANDIDATE"
    assert review_reproduction(m, runs[:1], r) == "PENDING"
    assert review_reproduction(m, runs, None) == "REVIEW_REQUIRED"
    assert review_reproduction(m, runs, replace(r, manifest="other")) == "REVIEW_REQUIRED"


def test_review_limits():
    m, runs, r = records()
    assert review_reproduction(m, runs, replace(r, reviewer=runs[0].operator)) == "REVIEW_REQUIRED"
    assert review_reproduction(m, runs, replace(r, independence_confirmed=False)) == "REVIEW_REQUIRED"
    assert review_reproduction(m, runs, replace(r, evidence_reviewed=False)) == "REVIEW_REQUIRED"
    assert review_reproduction(m, runs, replace(r, decision="REJECT")) == "REJECTED"
    assert review_reproduction(m, runs, r, revoked=[manifest_id(m)]) == "REVOKED"
