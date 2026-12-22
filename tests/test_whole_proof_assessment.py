from dataclasses import replace
from imia.proof_obligations import Obligation, State
from imia.statement_correspondence import StatementStructure
from imia.semantic_review import SemanticReview
from imia.semantic_registry import ReviewRegistry
from imia.execution_assessment import ExecutionAssessment
from imia.integrated_assessment import BoundExecution
from imia.whole_proof_assessment import assess_whole_proof


def setup_case():
    items = [Obligation(k, "p", k, "a" * 64, deps)
             for k, deps in [("a", ("b",)), ("b", ("c",)), ("c", ())]]
    statements = {i.id: (StatementStructure(i.statement, (), (), ()),
                         StatementStructure("formal " + i.id, (), (), ()))
                  for i in items}
    reviews = ReviewRegistry()
    executions = {}
    for i in items:
        original, formal = statements[i.id]
        reviews.append(SemanticReview(i.id, original, formal, "reviewer", "Checked", "ACCEPTED"))
        executions[i.id] = BoundExecution(i.id, i.source_sha256, formal,
                                           ExecutionAssessment(True, (), ()))
    return items, statements, reviews, executions


def test_all_consistent_is_review_ready_not_proven():
    items, statements, reviews, executions = setup_case()
    report = assess_whole_proof(items, "a", reviews, statements, executions)
    assert report.review_ready and report.semantic_ready
    assert len(report.execution_statuses) == 3
    assert report.proof_validity == "NOT_ASSESSED"
    assert all(i.state == State.OPEN for i in items)


def test_missing_transitive_execution():
    items, statements, reviews, executions = setup_case()
    del executions["c"]
    report = assess_whole_proof(items, "a", reviews, statements, executions)
    assert report.semantic_ready and not report.review_ready
    assert report.blockers == ("c",)
    assert dict(report.execution_statuses)["c"] == "MISSING_EXECUTION"


def test_inconsistent_binding_and_execution():
    items, statements, reviews, executions = setup_case()
    executions["b"] = replace(executions["b"], source_sha256="b" * 64)
    executions["c"] = replace(executions["c"],
        assessment=ExecutionAssessment(False, ("failed",), ()))
    report = assess_whole_proof(items, "a", reviews, statements, executions)
    assert not report.review_ready
    assert report.blockers == ("b", "c")
    assert dict(report.execution_statuses)["b"] == "INCONSISTENT_EXECUTION"


def test_stale_review_and_changed_formal_statement():
    items, statements, reviews, executions = setup_case()
    original, formal = statements["c"]
    statements["c"] = (original, replace(formal, statement="changed"))
    report = assess_whole_proof(items, "a", reviews, statements, executions)
    assert not report.semantic_ready and not report.review_ready
    assert report.blockers == ("c",)
    assert dict(report.execution_statuses)["c"] == "INCONSISTENT_EXECUTION"


def test_invalid_graph_fails_closed():
    items, statements, reviews, executions = setup_case()
    items[2].dependencies = ("a",)
    report = assess_whole_proof(items, "a", reviews, statements, executions)
    assert report.errors and not report.review_ready
