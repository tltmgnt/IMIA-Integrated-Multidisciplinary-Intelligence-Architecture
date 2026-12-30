import json
from pathlib import Path

from imia.validation_failure_triage import (
    SCHEMA,
    evaluate_validation_failure_points,
)

SHA_MAIN = "a" * 40
SHA_HEAD = "b" * 40


def pr(number, **overrides):
    item = {
        "number": number,
        "state": "open",
        "head_sha": SHA_HEAD,
        "base_branch": "main",
        "base_sha": SHA_MAIN,
        "mergeable": True,
        "mergeable_state": "clean",
        "changed_files": 2,
        "workflow_runs": [
            {
                "name": "CI",
                "head_sha": SHA_HEAD,
                "status": "completed",
                "conclusion": "success",
            }
        ],
    }
    item.update(overrides)
    return item


def snapshot(prs):
    return {
        "schema": SCHEMA,
        "repository": "owner/repo",
        "default_branch": "main",
        "default_branch_sha": SHA_MAIN,
        "branch_heads": {"main": SHA_MAIN},
        "pull_requests": prs,
        "integration_gaps": [],
    }


def test_clean_exact_head_has_no_findings():
    result = evaluate_validation_failure_points(snapshot([pr(1)]))
    assert result["findings"] == []
    assert result["acceptance"] == "NO_RECORDED_FAILURE_POINTS"


def test_failed_exact_head_ci_is_top_priority():
    item = pr(2, workflow_runs=[{
        "name": "Ruff",
        "head_sha": SHA_HEAD,
        "status": "completed",
        "conclusion": "failure",
    }])
    result = evaluate_validation_failure_points(snapshot([item]))
    assert result["findings"][0]["priority"] == "P0"
    assert result["findings"][0]["category"] == "EXACT_HEAD_CI_FAILURE"


def test_failed_exact_head_workflow_without_job_records_is_separate_from_test_failure():
    item = pr(30, workflow_runs=[{
        "name": "CI",
        "head_sha": SHA_HEAD,
        "status": "completed",
        "conclusion": "failure",
        "jobs": [],
    }])
    result = evaluate_validation_failure_points(snapshot([item]))
    finding = result["findings"][0]
    assert finding["priority"] == "P0"
    assert finding["category"] == "EXACT_HEAD_WORKFLOW_FAILED_NO_JOB_RECORDS"
    assert "zero job records" in finding["evidence"]
    assert "before changing source code" in finding["recommended_action"]


def test_failed_exact_head_workflow_with_job_records_remains_ci_failure():
    item = pr(31, workflow_runs=[{
        "name": "CI",
        "head_sha": SHA_HEAD,
        "status": "completed",
        "conclusion": "failure",
        "jobs": [{"name": "rust-agent", "conclusion": "failure"}],
    }])
    result = evaluate_validation_failure_points(snapshot([item]))
    assert result["findings"][0]["category"] == "EXACT_HEAD_CI_FAILURE"


def test_success_on_an_old_head_does_not_count():
    item = pr(3, workflow_runs=[{
        "name": "CI",
        "head_sha": "c" * 40,
        "status": "completed",
        "conclusion": "success",
    }])
    result = evaluate_validation_failure_points(snapshot([item]))
    assert any(x["category"] == "EXACT_HEAD_CI_MISSING" for x in result["findings"])


def test_pending_ci_is_not_accepted():
    item = pr(4, workflow_runs=[{
        "name": "CI",
        "head_sha": SHA_HEAD,
        "status": "in_progress",
        "conclusion": None,
    }])
    result = evaluate_validation_failure_points(snapshot([item]))
    assert any(x["category"] == "EXACT_HEAD_CI_PENDING" for x in result["findings"])


def test_dirty_branch_is_reported():
    result = evaluate_validation_failure_points(snapshot([pr(5, mergeable=False)]))
    assert any(x["category"] == "BRANCH_CONFLICT" for x in result["findings"])


def test_moved_base_is_reported():
    item = pr(6, base_sha="c" * 40)
    result = evaluate_validation_failure_points(snapshot([item]))
    assert any(x["category"] == "BASE_BRANCH_MOVED" for x in result["findings"])


def test_duplicate_workstreams_are_grouped():
    result = evaluate_validation_failure_points(snapshot([
        pr(7, workstream_key="W8.7"),
        pr(8, workstream_key="W8.7"),
    ]))
    finding = next(x for x in result["findings"] if x["category"] == "DUPLICATE_WORKSTREAM_CANDIDATES")
    assert finding["target"] == "W8.7"
    assert "#7" in finding["evidence"] and "#8" in finding["evidence"]


def test_scope_contract_is_enforced():
    result = evaluate_validation_failure_points(snapshot([
        pr(9, changed_files=100, expected_changed_files_max=1),
    ]))
    assert any(x["category"] == "CHANGESET_SCOPE_EXCEEDED" for x in result["findings"])


def test_unintegrated_capability_is_reported():
    data = snapshot([pr(10)])
    data["integration_gaps"] = [{
        "capability": "B17",
        "source_branch": "feature/b15",
        "target_branch": "main",
        "integrated": False,
    }]
    result = evaluate_validation_failure_points(data)
    assert any(x["category"] == "CAPABILITY_NOT_IN_TARGET_BRANCH" for x in result["findings"])


def test_closed_pr_is_not_triaged_as_open_work():
    result = evaluate_validation_failure_points(snapshot([
        pr(11, state="closed", workflow_runs=[]),
    ]))
    assert result["findings"] == []


def test_invalid_snapshot_is_fail_closed():
    result = evaluate_validation_failure_points({"schema": "wrong"})
    assert result["snapshot_errors"]
    assert result["acceptance"] == "BLOCKED"


def test_action_required_exact_head_is_not_green():
    item = pr(12, workflow_runs=[{
        "name": "manual approval",
        "head_sha": SHA_HEAD,
        "status": "completed",
        "conclusion": "action_required",
    }])
    result = evaluate_validation_failure_points(snapshot([item]))
    assert result["findings"][0]["category"] == "EXACT_HEAD_CI_NOT_GREEN"
    assert result["acceptance"] == "BLOCKED"


def test_repository_snapshot_flags_observed_failure_points():
    fixture = Path(__file__).parent / "fixtures" / "validation_failure_snapshot_2026-12-24.json"
    data = json.loads(fixture.read_text(encoding="utf-8"))
    result = evaluate_validation_failure_points(data)
    categories = {finding["category"] for finding in result["findings"]}
    assert "EXACT_HEAD_CI_FAILURE" in categories
    assert "EXACT_HEAD_CI_NOT_GREEN" in categories
    assert "EXACT_HEAD_CI_MISSING" in categories
    assert "DUPLICATE_WORKSTREAM_CANDIDATES" in categories
    assert "CHANGESET_SCOPE_EXCEEDED" in categories
    assert "BASE_BRANCH_MOVED" in categories
    assert "CAPABILITY_NOT_IN_TARGET_BRANCH" in categories
    assert result["acceptance"] == "BLOCKED"


def test_fi012_missing_declared_required_job_fails_closed():
    item = pr(40, workflow_runs=[{
        "name": "CI",
        "head_sha": SHA_HEAD,
        "status": "completed",
        "conclusion": "success",
        "required_jobs": ["unit-tests", "clippy"],
        "jobs": [{"name": "unit-tests", "conclusion": "success"}],
    }])
    result = evaluate_validation_failure_points(snapshot([item]))
    finding = next(x for x in result["findings"] if x["category"] == "EXACT_HEAD_REQUIRED_JOB_NOT_SATISFIED")
    assert "missing=clippy" in finding["evidence"]
    assert result["acceptance"] == "BLOCKED"


def test_fi012_skipped_declared_required_job_is_not_a_pass():
    item = pr(41, workflow_runs=[{
        "name": "CI",
        "head_sha": SHA_HEAD,
        "status": "completed",
        "conclusion": "success",
        "required_jobs": ["unit-tests", "lean-proof"],
        "jobs": [
            {"name": "unit-tests", "conclusion": "success"},
            {"name": "lean-proof", "conclusion": "skipped"},
        ],
    }])
    result = evaluate_validation_failure_points(snapshot([item]))
    finding = next(x for x in result["findings"] if x["category"] == "EXACT_HEAD_REQUIRED_JOB_NOT_SATISFIED")
    assert "skipped=lean-proof" in finding["evidence"]


def test_fi012_missing_job_metadata_is_unverified_not_inferred_success():
    item = pr(42, workflow_runs=[{
        "name": "CI",
        "head_sha": SHA_HEAD,
        "status": "completed",
        "conclusion": "success",
        "required_jobs": ["unit-tests"],
    }])
    result = evaluate_validation_failure_points(snapshot([item]))
    assert any(x["category"] == "EXACT_HEAD_REQUIRED_JOB_EVIDENCE_MISSING" for x in result["findings"])
    assert result["acceptance"] == "BLOCKED"


def test_fi012_non_success_declared_job_is_reported_even_if_workflow_summary_is_green():
    item = pr(43, workflow_runs=[{
        "name": "CI",
        "head_sha": SHA_HEAD,
        "status": "completed",
        "conclusion": "success",
        "required_jobs": ["unit-tests"],
        "jobs": [{"name": "unit-tests", "conclusion": "failure"}],
    }])
    result = evaluate_validation_failure_points(snapshot([item]))
    finding = next(x for x in result["findings"] if x["category"] == "EXACT_HEAD_REQUIRED_JOB_NOT_SATISFIED")
    assert "non-success=unit-tests" in finding["evidence"]
