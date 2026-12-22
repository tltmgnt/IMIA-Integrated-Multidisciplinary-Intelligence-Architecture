from dataclasses import replace
from imia.obligation_correspondence import ObligationBinding, assess_correspondence
from imia.proof_obligations import Obligation, State
from imia.execution_attestation import ExecutionStatement
from imia.verification_provenance import VerificationProvenance

A, B, C, D = (c * 64 for c in "abcd")


def fixture():
    items = [Obligation("o", "p", "statement", D)]
    binding = ObligationBinding("o", D, A, B, C)
    statement = ExecutionStatement(VerificationProvenance(A, B, "lean", C, "env", "run"),
                                   ("root",), (), C, "success")
    from imia.assumption_closure import Assumption
    statement = replace(statement, assumptions=(Assumption("root"),))
    return items, binding, statement


def check(items, binding, statement):
    return assess_correspondence(items, binding, statement,
                                 trusted_assumptions=frozenset({"root"}))


def test_matching_does_not_verify():
    items, b, s = fixture()
    r = check(items, b, s)
    assert r.matches
    assert r.proof_validity == "NOT_ASSESSED"
    assert r.assessment.unresolved == ("o",)
    assert items[0].state == State.OPEN


def test_source_and_candidate_mismatch():
    items, b, s = fixture()
    assert not check(items, replace(b, source_sha256=A), s).matches
    assert not check(items, replace(b, candidate_digest=D), s).matches


def test_theorem_and_result_mismatch():
    items, b, s = fixture()
    assert not check(items, replace(b, theorem_digest=D), s).matches
    assert not check(items, replace(b, result_digest=D), s).matches


def test_missing_and_duplicate_obligation():
    items, b, s = fixture()
    assert not check([], b, s).matches
    assert not check(items + items, b, s).matches
