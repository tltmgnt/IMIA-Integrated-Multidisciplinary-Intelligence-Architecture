from dataclasses import replace
from imia.assumption_closure import Assumption
from imia.execution_attestation import ExecutionStatement
from imia.verification_provenance import VerificationProvenance
from imia.execution_assessment import assess_execution

A, B, C = "a" * 64, "b" * 64, "c" * 64


def fixture():
    p = VerificationProvenance(A, B, "lean", C, "env", "run")
    return ExecutionStatement(p, ("root",), (Assumption("root"),), C, "success")


def assess(s):
    return assess_execution(s, candidate_digest=A, theorem_digest=B,
                            result_digest=C, trusted_assumptions=frozenset({"root"}))


def test_consistent_is_not_proof():
    r = assess(fixture())
    assert r.consistent
    assert r.proof_validity == "NOT_ASSESSED"
    assert r.reachable_assumptions == ("root",)


def test_identity_mismatch():
    s = fixture()
    r = assess(replace(s, provenance=replace(s.provenance, candidate_digest=B)))
    assert not r.consistent
    assert "candidate mismatch" in r.errors


def test_missing_assumption():
    r = assess(replace(fixture(), assumptions=()))
    assert not r.consistent
    assert "missing: root" in r.errors


def test_cycle_and_failure():
    r = assess(replace(fixture(), assumptions=(Assumption("root", ("root",)),),
                       outcome="failure"))
    assert not r.consistent
    assert "cycle: root" in r.errors
    assert "execution not successful" in r.errors
    assert r.proof_validity == "NOT_ASSESSED"
