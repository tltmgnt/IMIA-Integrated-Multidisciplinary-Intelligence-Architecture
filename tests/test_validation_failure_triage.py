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
