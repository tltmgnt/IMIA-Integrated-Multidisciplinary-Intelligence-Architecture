from __future__ import annotations

import json

import pytest

from imia.github_repair_adapter import GitHubRESTReadOnlyAdapter
from imia.github_repair_workflow import GitHubWorkflowError

HEAD = "a" * 40
BASE = "b" * 40


class FakeTransport:
    def __init__(self, responses):
        self.responses = responses
        self.calls = []

    def __call__(self, **kwargs):
        self.calls.append(kwargs)
        response = self.responses.get(kwargs["url"])
        if response is None:
            raise AssertionError(f"unexpected request: {kwargs['url']}")
        return response


def response(value, status=200, headers=None):
    body = value if isinstance(value, bytes) else json.dumps(value).encode()
    return status, headers or {}, body


def adapter(transport):
    return GitHubRESTReadOnlyAdapter("read-token", transport=transport)


def test_reads_pr_snapshot_and_exact_head_check_inventory():
    root = "https://api.github.com"
    transport = FakeTransport({
        f"{root}/repos/org/repo/pulls/7": response({
            "state": "open", "base": {"sha": BASE},
            "head": {"sha": HEAD, "ref": "feature"}, "mergeable": True,
        }),
        f"{root}/repos/org/repo/commits/{HEAD}/check-runs?per_page=100&page=1": response({
            "check_runs": [{
                "id": 101, "name": "unit", "status": "completed",
                "conclusion": "success", "head_sha": HEAD,
            }]
        }),
    })
    github = adapter(transport)
    pr = github.get_pull_request("org/repo", 7)
    checks = github.get_check_runs("org/repo", HEAD)
    assert (pr.repository, pr.number, pr.head_sha, pr.mergeable) == ("org/repo", 7, HEAD, True)
    assert len(checks) == 1
    assert checks[0].name == "unit"
    assert checks[0].run_id == "101"
    assert "Bearer read-token" in transport.calls[0]["headers"]["Authorization"]


def test_failed_check_resolves_one_matching_failed_job():
    root = "https://api.github.com"
    transport = FakeTransport({
        f"{root}/repos/org/repo/commits/{HEAD}/check-runs?per_page=100&page=1": response({
            "check_runs": [{
                "id": 202, "name": "unit", "status": "completed",
                "conclusion": "failure", "head_sha": HEAD,
                "details_url": "https://github.com/org/repo/actions/runs/303",
                "output": {"summary": "AssertionError: mismatch"},
            }]
        }),
        f"{root}/repos/org/repo/actions/runs/303/jobs?per_page=100&page=1": response({
            "jobs": [
                {"id": 404, "name": "unit", "conclusion": "failure"},
                {"id": 405, "name": "lint", "conclusion": "success"},
            ]
        }),
    })
    check = adapter(transport).get_check_runs("org/repo", HEAD)[0]
    assert check.job_id == "404"
    assert "AssertionError" in check.diagnostic


def test_job_log_redirect_never_forwards_api_bearer_token():
    root = "https://api.github.com"
    storage = "https://logs.example.invalid/job.log"
    transport = FakeTransport({
        f"{root}/repos/org/repo/actions/jobs/404/logs": response(
            b"", status=302, headers={"Location": storage}),
        storage: response(b"AssertionError: bad result\nAuthorization: Bearer log-secret"),
    })
    log = adapter(transport).get_job_log("org/repo", "404")
    assert "AssertionError" in log
    assert "log-secret" not in log
    assert "Authorization" in transport.calls[0]["headers"]
    assert "Authorization" not in transport.calls[1]["headers"]


def test_job_log_rejects_unsafe_redirect_and_invalid_job_id():
    root = "https://api.github.com"
    transport = FakeTransport({
        f"{root}/repos/org/repo/actions/jobs/404/logs": response(
            b"", status=302, headers={"Location": "http://insecure.example/log"}),
    })
    github = adapter(transport)
    with pytest.raises(GitHubWorkflowError, match="safe HTTPS"):
        github.get_job_log("org/repo", "404")
    with pytest.raises(GitHubWorkflowError, match="numeric"):
        github.get_job_log("org/repo", "../404")


def test_adapter_is_read_only_and_rejects_unsafe_targets():
    github = adapter(FakeTransport({}))
    with pytest.raises(GitHubWorkflowError, match="read-only"):
        github.upsert_pull_request_comment("org/repo", 7, "marker", "body")
    with pytest.raises(GitHubWorkflowError, match="safe owner/name"):
        github.get_pull_request("../org/repo", 7)
    with pytest.raises(ValueError, match="HTTPS"):
        GitHubRESTReadOnlyAdapter("token", api_url="http://api.github.com")
