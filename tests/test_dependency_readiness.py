from dataclasses import replace
from imia.proof_obligations import Obligation, State
from imia.statement_correspondence import StatementStructure
from imia.semantic_review import SemanticReview
from imia.semantic_registry import ReviewRegistry
from imia.dependency_readiness import assess_dependency_readiness


def setup_graph():
    items = [Obligation(k, "p", k, "a" * 64, deps)
             for k, deps in [("a", ("b", "c")), ("b", ("c",)), ("c", ())]]
    statements = {i.id: (StatementStructure(i.statement, (), (), ()),
                         StatementStructure("formal " + i.id, (), (), ()))
                  for i in items}
    reviews = ReviewRegistry()
    for key, pair in statements.items():
        reviews.append(SemanticReview(key, *pair, "reviewer", "Checked", "ACCEPTED"))
    return items, statements, reviews


def test_all_dependencies_accepted():
    items, statements, reviews = setup_graph()
    result = assess_dependency_readiness(items, "a", reviews, statements)
    assert result.semantic_ready
    assert len(result.statuses) == 3
    assert result.proof_validity == "NOT_ASSESSED"
    assert all(i.state == State.OPEN for i in items)


def test_transitive_staleness_and_conflict():
    items, statements, reviews = setup_graph()
    a, b = statements["c"]
    statements["c"] = (a, replace(b, statement="changed"))
    result = assess_dependency_readiness(items, "a", reviews, statements)
    assert result.blockers == ("c",)
    assert dict(result.statuses)["c"] == "STALE"
    statements["c"] = (a, b)
    reviews.append(SemanticReview("c", a, b, "other", "Disagrees", "REJECTED"))
    assert dict(assess_dependency_readiness(items, "a", reviews, statements).statuses)["c"] == "CONFLICT"


def test_missing_and_mismatched_statements():
    items, statements, reviews = setup_graph()
    del statements["b"]
    a, b = statements["c"]
    statements["c"] = (replace(a, statement="wrong"), b)
    result = assess_dependency_readiness(items, "a", reviews, statements)
    assert result.blockers == ("b", "c")
    assert not result.semantic_ready


def test_invalid_graph_and_unknown_root():
    items, statements, reviews = setup_graph()
    assert not assess_dependency_readiness(items, "missing", reviews, statements).semantic_ready
    items[2].dependencies = ("a",)
    result = assess_dependency_readiness(items, "a", reviews, statements)
    assert result.errors and not result.semantic_ready
