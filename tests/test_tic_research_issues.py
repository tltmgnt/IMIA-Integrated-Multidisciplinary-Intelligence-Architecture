import pytest
from imia.tic_research_issues import TICResearchIssue, TICResearchIssueRegistry

def issue(**changes):
    values = dict(issue_id="issue-1", kind="CONTRADICTION", finding_ids=("finding-1",),
                  claim_ids=("claim-1",), summary="Observed result conflicts with claim",
                  evidence_ids=("ev-1",), uncertainty_kind="CONFLICTING",
                  resolution_criteria=("independent replication",))
    values.update(changes)
    return TICResearchIssue(**values)

def test_contradiction_and_counterexample_records_preserve_links():
    registry = TICResearchIssueRegistry()
    registry.add(issue())
    registry.add(issue(issue_id="issue-2", kind="COUNTEREXAMPLE"))
    assert len(registry.issues) == 2
    assert registry.validate({"finding-1"}, {"claim-1"}, {"ev-1"}) == []

def test_missing_evidence_record_and_resolution_plan():
    registry = TICResearchIssueRegistry()
    registry.add(issue(kind="MISSING_EVIDENCE", finding_ids=(), missing_evidence=("calibration certificate",)))
    plan = registry.resolution_plan("issue-1")
    assert plan["required_evidence"] == ["calibration certificate"]
    assert plan["claim_mutated"] is False

def test_unresolved_refs_are_reported():
    registry = TICResearchIssueRegistry([issue()])
    errors = registry.validate(set(), set(), set())
    assert "unresolved finding reference: finding-1" in errors
    assert "unresolved claim reference: claim-1" in errors
    assert "unresolved evidence reference: ev-1" in errors

def test_unknown_uncertainty_and_resolution_without_review_fail():
    with pytest.raises(ValueError, match="unsupported uncertainty kind"):
        TICResearchIssueRegistry().add(issue(uncertainty_kind="MAYBE"))
    with pytest.raises(ValueError, match="review_record_id"):
        TICResearchIssueRegistry().add(issue(state="RESOLVED"))

def test_round_trip_is_deterministic():
    registry = TICResearchIssueRegistry([issue()])
    assert TICResearchIssueRegistry.from_dict(registry.to_dict()).to_dict() == registry.to_dict()

def test_duplicate_issue_id_is_rejected():
    registry = TICResearchIssueRegistry()
    registry.add(issue())
    with pytest.raises(ValueError, match="duplicate issue id"):
        registry.add(issue())