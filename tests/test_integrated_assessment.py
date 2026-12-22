from dataclasses import replace
from imia.proof_obligations import Obligation, State
from imia.statement_correspondence import StatementStructure
from imia.semantic_review import SemanticReview
from imia.semantic_registry import ReviewRegistry
from imia.execution_assessment import ExecutionAssessment
from imia.integrated_assessment import BoundExecution, assess_integrated


def setup_case():
    original = StatementStructure("P", (), (), ())
    formal = StatementStructure("formal P", (), (), ())
    item = Obligation("O", "problem", "P", "a" * 64)
    registry = ReviewRegistry()
    review = SemanticReview("O", original, formal, "reviewer", "Checked", "ACCEPTED")
    execution = BoundExecution("O", item.source_sha256, formal,
                               ExecutionAssessment(True, (), ()))
    return item, original, formal, registry, review, execution


def test_full_path_is_read_only_and_not_proof():
    item, original, formal, registry, review, execution = setup_case()
    registry.append(review)
    report = assess_integrated([item], "O", original, formal, registry, execution)
    assert report.review_gate_passed
    assert report.proof_validity == "NOT_ASSESSED"
    assert report.unresolved_obligations == ("O",)
    assert item.state == State.OPEN


def test_missing_and_stale_block():
    item, original, formal, registry, review, execution = setup_case()
    assert not assess_integrated([item], "O", original, formal, registry, execution).review_gate_passed
    registry.append(review)
    changed = replace(formal, statement="different")
    report = assess_integrated([item], "O", original, changed, registry, execution)
    assert report.semantic_status == "STALE"
    assert not report.review_gate_passed


def test_conflict_and_execution_mismatch_block():
    item, original, formal, registry, review, execution = setup_case()
    registry.append(review)
    registry.append(replace(review, decision="REJECTED"))
    report = assess_integrated([item], "O", original, formal, registry, execution)
    assert report.semantic_status == "CONFLICT"
    assert not report.review_gate_passed
    registry = ReviewRegistry()
    registry.append(review)
    wrong = replace(execution, obligation_id="other", source_sha256="b" * 64)
    report = assess_integrated([item], "O", original, formal, registry, wrong)
    assert not report.review_gate_passed
    assert "execution obligation mismatch" in report.errors
    assert "source digest mismatch" in report.errors


def test_invalid_registry_and_execution_block():
    item, original, formal, registry, review, execution = setup_case()
    registry.append(review)
    bad = replace(execution, assessment=ExecutionAssessment(False, ("bad",), ()))
    assert not assess_integrated([item], "O", original, formal, registry, bad).review_gate_passed
    item.dependencies = ("missing",)
    assert not assess_integrated([item], "O", original, formal, registry, execution).review_gate_passed
