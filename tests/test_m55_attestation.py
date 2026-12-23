from dataclasses import replace
from m55_attestation import Run, assess, digest, manifest_id


def setup_records():
    m = {"claim": "P implies P", "scope": "propositional",
         "input_digest": digest(b"input"), "expected_output_digest": digest(b"output")}
    a = Run(manifest_id(m), "checker-a", "1", "operator-a", "env-a", "PASS", digest(b"output"))
    b = Run(manifest_id(m), "checker-b", "2", "operator-b", "env-b", "PASS", digest(b"output"))
    return m, a, b


def test_candidate_not_assured():
    m, a, b = setup_records()
    assert assess(m, [a, b]).status == "CANDIDATE_REPRODUCTION"
    assert assess(m, [a]).status == "PENDING"
    assert assess(m, [a, replace(b, operator=a.operator)]).status == "PENDING"
    assert assess(m, [a, replace(b, verifier=a.verifier)]).status == "PENDING"


def test_mismatch_and_failure():
    m, a, b = setup_records()
    assert assess(m, [a, replace(b, manifest="other")]).status == "BLOCKED"
    assert assess(m, [a, replace(b, result="FAIL")]).status == "BLOCKED"
    assert assess(m, [a, replace(b, output="other")]).status == "BLOCKED"
    assert assess(dict(m, scope="changed"), [a, b]).status == "BLOCKED"


def test_revocation():
    m, a, b = setup_records()
    assert assess(m, [a, b], revoked=[manifest_id(m)]).status == "REVOKED"
    assert assess(m, [a, b], revoked=[m["input_digest"]]).status == "REVOKED"
    assert assess(m, [a, b], revoked=[a.output]).status == "REVOKED"


def test_invalid():
    m, a, b = setup_records()
    assert assess({}, []).status == "BLOCKED"
    assert assess(m, ["not a run"]).status == "BLOCKED"
    assert assess(m, [replace(a, version="")]).status == "BLOCKED"
    assert assess(m, []).status == "PENDING"
    assert manifest_id(m) == manifest_id(dict(reversed(list(m.items()))))
