import pytest
from imia.bounded_discovery import ReviewRegistry
from imia.discovery_workflow import run
from imia.discovery_review import handoff, status, record
from imia.proof_review import record_review


def test_review_lifecycle(tmp_path):
    reg = ReviewRegistry(str(tmp_path / "review.db"))
    report = run([1, 2, 1])
    assert status(reg, report)["review_state"] == "UNREVIEWED"
    review = record_review(handoff(report), reviewer="R", author="A",
                           decision="ACCEPTED", rationale="Checked",
                           evidence=["coefficient comparison"])
    record(reg, report, review)
    assert status(reg, report)["review_state"] == "ACCEPTED"
    assert status(reg, report)["proof_validity"] == "NOT_ASSESSED"
    changed = run([2, 1])
    assert status(reg, changed)["review_state"] == "UNREVIEWED"
    with pytest.raises(ValueError):
        record(reg, changed, review)
    reg.close()


def test_unresolved_cannot_be_accepted(tmp_path):
    reg = ReviewRegistry(str(tmp_path / "review.db"))
    report = run([0, -1, 0, 1], degree=0, bound=0, points=(-1, 0, 1))
    review = record_review(handoff(report), reviewer="R", author="A",
                           decision="ACCEPTED", rationale="test",
                           evidence=["sample"])
    with pytest.raises(ValueError):
        record(reg, report, review)
    reg.close()


def test_corrupt_report_rejected():
    report = run([1])
    report["payload"]["lhs"] = [9]
    with pytest.raises(ValueError):
        handoff(report)
