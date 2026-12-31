from __future__ import annotations

import pytest

from imia.github_repair_workflow import (
    CheckSnapshot,
    GitHubWorkflowError,
    PullRequestSnapshot,
    WorkflowPolicy,
    run_github_repair_observation,
)
from imia.research_event_store import ResearchEventStore

REPO = "owner/repo"
HEAD = "a" * 40
BASE = "b" * 40


class FakeGitHub:
    def __init__(self, checks, *, snapshots=None, logs=None):
        self.checks = checks
        self.snapshots = snapshots or [PullRequestSnapshot(REPO, 7, "open", BASE, HEAD, "feature", True)]
        self.logs = logs or {}
        self.comments = []

    def get_pull_request(self, repository, number):
        return self.snapshots.pop(0) if len(self.snapshots) > 1 else self.snapshots[0]

    def get_check_runs(self, repository, head_sha):
        assert head_sha == HEAD
        return self.checks

    def get_job_log(self, repository, job_id):
        return self.logs.get(job_id, "")

    def upsert_pull_request_comment(self, repository, number, marker, body):
        self.comments.append((marker, body))
        return "comment-1"


def test_exact_head_success_is_recorded_and_comment_is_idempotent_at_adapter(tmp_path):
    store = ResearchEventStore(tmp_path / "events.sqlite")
    github = FakeGitHub([CheckSnapshot("unit", "completed", "success", HEAD, "run-1")])
    report = run_github_repair_observation(
        github=github, event_store=store, session_id="s", repository=REPO,
        pr_number=7, workflow_id="wf-1",
        policy=WorkflowPolicy(("unit",), allow_status_comments=True),
    )
    assert report.status == "READY_FOR_REPAIR_REVIEW"
    assert report.check_counts["success"] == 1
    assert report.comment_id == "comment-1"
    events = store.read_events("s")
    assert any(item["event_type"] == "UEEE_E097" for item in events)
    assert events[-1]["event_type"] == "GITHUB_REPAIR_WORKFLOW_OBSERVED"


def test_failure_requires_retained_log_identity_and_diagnostic(tmp_path):
    store = ResearchEventStore(tmp_path / "events.sqlite")
    github = FakeGitHub(
        [CheckSnapshot("unit", "completed", "failure", HEAD, "run-1", job_id="job-1")],
        logs={"job-1": "AssertionError: mismatch"},
    )
    report = run_github_repair_observation(
        github=github, event_store=store, session_id="s", repository=REPO,
        pr_number=7, workflow_id="wf-2", policy=WorkflowPolicy(("unit",)),
    )
    assert report.status == "BLOCKED"
    failure = next(x for x in store.read_events("s") if x["event_type"] == "UEEE_E098")
    assert failure["payload"]["details"]["log_artifact_id"] == "github-actions-job:job-1"


@pytest.mark.parametrize("status,conclusion,event_type", [
    ("queued", None, "UEEE_E099"),
    ("completed", "cancelled", "UEEE_E100"),
    ("completed", "timed_out", "UEEE_E101"),
    ("completed", "skipped", "UEEE_E102"),
])
def test_non_success_outcomes_are_distinguished(tmp_path, status, conclusion, event_type):
    store = ResearchEventStore(tmp_path / "events.sqlite")
    kwargs = {"timeout_seconds": 60} if conclusion == "timed_out" else {}
    github = FakeGitHub([CheckSnapshot("unit", status, conclusion, HEAD, "run-1", **kwargs)])
    run_github_repair_observation(
        github=github, event_store=store, session_id="s", repository=REPO,
        pr_number=7, workflow_id=f"wf-{event_type}", policy=WorkflowPolicy(("unit",)),
    )
    assert any(x["event_type"] == event_type for x in store.read_events("s"))


def test_missing_required_check_blocks_and_records_e103(tmp_path):
    store = ResearchEventStore(tmp_path / "events.sqlite")
    github = FakeGitHub([])
    report = run_github_repair_observation(
        github=github, event_store=store, session_id="s", repository=REPO,
        pr_number=7, workflow_id="wf-missing", policy=WorkflowPolicy(("unit",)),
    )
    assert report.status == "BLOCKED"
    assert any(x["event_type"] == "UEEE_E103" for x in store.read_events("s"))


def test_stale_check_and_concurrent_head_change_block(tmp_path):
    store = ResearchEventStore(tmp_path / "events.sqlite")
    changed = "c" * 40
    github = FakeGitHub(
        [CheckSnapshot("unit", "completed", "success", changed, "run-old")],
        snapshots=[
            PullRequestSnapshot(REPO, 7, "open", BASE, HEAD, "feature", True),
            PullRequestSnapshot(REPO, 7, "open", BASE, changed, "feature", True),
        ],
    )
    report = run_github_repair_observation(
        github=github, event_store=store, session_id="s", repository=REPO,
        pr_number=7, workflow_id="wf-stale", policy=WorkflowPolicy(("unit",)),
    )
    assert report.status == "BLOCKED"
    types = [x["event_type"] for x in store.read_events("s")]
    assert "UEEE_E104" in types
    assert "UEEE_E105" in types


def test_closed_pr_and_bad_adapter_identity_fail_closed(tmp_path):
    store = ResearchEventStore(tmp_path / "events.sqlite")
    github = FakeGitHub([], snapshots=[PullRequestSnapshot(REPO, 7, "closed", BASE, HEAD, "feature", True)])
    with pytest.raises(GitHubWorkflowError, match="open"):
        run_github_repair_observation(
            github=github, event_store=store, session_id="s", repository=REPO,
            pr_number=7, workflow_id="wf-closed", policy=WorkflowPolicy(("unit",)),
        )


def test_workflow_observation_replay_is_append_only_and_idempotent(tmp_path):
    store = ResearchEventStore(tmp_path / "events.sqlite")
    github = FakeGitHub([CheckSnapshot("unit", "completed", "success", HEAD, "run-1")])
    kwargs = {
        "github": github, "event_store": store, "session_id": "s",
        "repository": REPO, "pr_number": 7, "workflow_id": "wf-replay",
        "policy": WorkflowPolicy(("unit",), allow_status_comments=True),
    }
    first = run_github_repair_observation(**kwargs)
    first_count = len(store.read_events("s"))
    second = run_github_repair_observation(**kwargs)
    assert first.status == second.status == "READY_FOR_REPAIR_REVIEW"
    assert len(store.read_events("s")) == first_count
    assert first.event_count > 0
    assert second.event_count == 0


def test_unknown_mergeability_fails_closed(tmp_path):
    store = ResearchEventStore(tmp_path / "events.sqlite")
    github = FakeGitHub(
        [], snapshots=[PullRequestSnapshot(REPO, 7, "open", BASE, HEAD, "feature", None)]
    )
    with pytest.raises(GitHubWorkflowError, match="false or unknown"):
        run_github_repair_observation(
            github=github, event_store=store, session_id="s", repository=REPO,
            pr_number=7, workflow_id="wf-unknown-mergeability",
            policy=WorkflowPolicy(("unit",)),
        )
