from imia.proof_obligations import Obligation, State
from imia.execution_assessment import ExecutionAssessment
from imia.obligation_assessment import assess_obligation


def item(key, deps=()):
    return Obligation(key, "problem", "Review " + key, "a" * 64, deps)


def test_dependency_closure_remains_unresolved():
    items = [item("a", ("b",)), item("b")]
    result = assess_obligation(items, "a", ExecutionAssessment(True, (), ()))
    assert result.unresolved == ("a", "b")
    assert result.proof_validity == "NOT_ASSESSED"
    assert all(x.state == State.OPEN for x in items)


def test_inconsistent_execution():
    result = assess_obligation([item("a")], "a", ExecutionAssessment(False, ("bad",), ()))
    assert "execution inconsistent" in result.errors


def test_missing_and_cyclic_dependencies():
    execution = ExecutionAssessment(True, (), ())
    assert assess_obligation([item("a", ("missing",))], "a", execution).errors
    assert assess_obligation([item("a", ("a",))], "a", execution).errors
    assert assess_obligation([item("a")], "missing", execution).errors


def test_verified_state_not_accepted():
    a = item("a")
    a.state = State.VERIFIED
    assert assess_obligation([a], "a", ExecutionAssessment(True, (), ())).errors
