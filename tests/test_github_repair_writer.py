from __future__ import annotations

import base64
import hashlib
import json

import pytest

from imia.pr_repair_orchestrator import HostAuthorization, PatchFile, PatchProposal
from imia.github_repair_writer import AuthorizedGitHubBranchWriter, GitHubWriteError

HEAD = "a" * 40
CANDIDATE = "b" * 40
TREE = "c" * 40
BLOB = "d" * 40
NOW = "2026-12-31T12:00:00Z"
BEFORE = "value = 1\n"
AFTER = "value = 2\n"
PATH = "src/example.py"


def setup_objects():
    proposal = PatchProposal(
        "org/repo", 7, HEAD, "worker-1",
        (PatchFile(PATH, hashlib.sha256(BEFORE.encode()).hexdigest(),
                   hashlib.sha256(AFTER.encode()).hexdigest(), 1, 1),),
        "proposal-1",
    )
    authorization = HostAuthorization(
        "human-operator", "org/repo", 7, HEAD, (PATH,), 1, 2, 2,
        "2026-12-31T11:00:00Z", "2026-12-31T13:00:00Z", "approval-1",
    )
    return proposal, authorization


class FakeTransport:
    def __init__(self, *, drift=False, update_status=200):
        self.calls = []
        self.drift = drift
        self.update_status = update_status
        self.ref_sha = HEAD
        self.pr_reads = 0

    def __call__(self, *, method, url, headers, body, timeout):
        self.calls.append((method, url, headers, body))
        root = "https://api.github.com"
        if url == f"{root}/repos/org/repo/pulls/7":
            self.pr_reads += 1
            sha = ("e" * 40) if self.drift and self.pr_reads > 1 else HEAD
            return 200, {}, json.dumps({
                "state": "open", "head": {"ref": "feature-fix", "sha": sha,
                               "repo": {"full_name": "org/repo"}},
                "base": {"ref": "main"},
            }).encode()
        if url == f"{root}/repos/org/repo":
            return 200, {}, json.dumps({"default_branch": "main"}).encode()
        if url == f"{root}/repos/org/repo/git/ref/heads/feature-fix":
            return 200, {}, json.dumps({"object": {"sha": self.ref_sha}}).encode()
        if url == f"{root}/repos/org/repo/contents/{PATH}?ref={HEAD}":
            return 200, {}, json.dumps({
                "type": "file", "encoding": "base64",
                "content": base64.b64encode(BEFORE.encode()).decode(),
            }).encode()
        if url == f"{root}/repos/org/repo/git/commits/{HEAD}":
            return 200, {}, json.dumps({"tree": {"sha": TREE}}).encode()
        if method == "POST" and url == f"{root}/repos/org/repo/git/blobs":
            return 201, {}, json.dumps({"sha": BLOB}).encode()
        if method == "POST" and url == f"{root}/repos/org/repo/git/trees":
            return 201, {}, json.dumps({"sha": TREE}).encode()
        if method == "POST" and url == f"{root}/repos/org/repo/git/commits":
            return 201, {}, json.dumps({"sha": CANDIDATE}).encode()
        if method == "PATCH" and url == f"{root}/repos/org/repo/git/refs/heads/feature-fix":
            if self.update_status != 200:
                return self.update_status, {}, b'{"message":"not fast forward"}'
            self.ref_sha = CANDIDATE
            return 200, {}, json.dumps({"object": {"sha": CANDIDATE}}).encode()
        raise AssertionError(f"unexpected request: {method} {url}")


def test_authorized_writer_updates_only_open_pr_head_with_fast_forward_commit():
    proposal, authorization = setup_objects()
    transport = FakeTransport()
    writer = AuthorizedGitHubBranchWriter("host-token", transport=transport)
    result = writer.apply(
        repository="org/repo", pr_number=7, expected_head_sha=HEAD,
        proposal=proposal, authorization=authorization,
        file_contents={PATH: AFTER}, now=NOW, commit_message="Fix regression",
    )
    assert result == {
        "status": "COMMITTED_TO_PR_BRANCH", "repository": "org/repo",
        "pr_number": 7, "branch": "feature-fix", "parent_sha": HEAD,
        "candidate_sha": CANDIDATE, "changed_paths": [PATH],
        "merge_performed": False, "approval_performed": False,
        "default_branch_modified": False,
    }
    patch_calls = [call for call in transport.calls if call[0] == "PATCH"]
    assert len(patch_calls) == 1
    assert json.loads(patch_calls[0][3]) == {"force": False, "sha": CANDIDATE}
    assert all(call[2]["Authorization"] == "Bearer host-token" for call in transport.calls)


def test_writer_stops_when_pr_head_drifts_before_ref_update():
    proposal, authorization = setup_objects()
    transport = FakeTransport(drift=True)
    writer = AuthorizedGitHubBranchWriter("host-token", transport=transport)
    with pytest.raises(GitHubWriteError, match="drifted before ref update"):
        writer.apply(
            repository="org/repo", pr_number=7, expected_head_sha=HEAD,
            proposal=proposal, authorization=authorization,
            file_contents={PATH: AFTER}, now=NOW, commit_message="Fix regression",
        )
    assert not any(call[0] == "PATCH" for call in transport.calls)


def test_writer_rejects_content_drift_and_proposal_content_mismatch():
    proposal, authorization = setup_objects()
    transport = FakeTransport()
    writer = AuthorizedGitHubBranchWriter("host-token", transport=transport)
    with pytest.raises(GitHubWriteError, match="content digest mismatch"):
        writer.apply(
            repository="org/repo", pr_number=7, expected_head_sha=HEAD,
            proposal=proposal, authorization=authorization,
            file_contents={PATH: "value = 3\n"}, now=NOW, commit_message="Fix regression",
        )


def test_writer_rejects_non_fast_forward_and_never_forces_update():
    proposal, authorization = setup_objects()
    transport = FakeTransport(update_status=422)
    writer = AuthorizedGitHubBranchWriter("host-token", transport=transport)
    with pytest.raises(GitHubWriteError, match="HTTP 422"):
        writer.apply(
            repository="org/repo", pr_number=7, expected_head_sha=HEAD,
            proposal=proposal, authorization=authorization,
            file_contents={PATH: AFTER}, now=NOW, commit_message="Fix regression",
        )
    patch_calls = [call for call in transport.calls if call[0] == "PATCH"]
    assert len(patch_calls) == 1
    assert json.loads(patch_calls[0][3])["force"] is False


def test_writer_refuses_closed_pr_and_default_branch():
    proposal, authorization = setup_objects()
    transport = FakeTransport()
    original = transport.__call__

    def closed(*, method, url, headers, body, timeout):
        if url.endswith("/pulls/7"):
            return 200, {}, json.dumps({
                "state": "closed", "head": {"ref": "feature-fix", "sha": HEAD,
                                       "repo": {"full_name": "org/repo"}},
                "base": {"ref": "main"},
            }).encode()
        return original(method=method, url=url, headers=headers, body=body, timeout=timeout)

    writer = AuthorizedGitHubBranchWriter("host-token", transport=closed)
    with pytest.raises(GitHubWriteError, match="open pull requests"):
        writer.apply(
            repository="org/repo", pr_number=7, expected_head_sha=HEAD,
            proposal=proposal, authorization=authorization,
            file_contents={PATH: AFTER}, now=NOW, commit_message="Fix regression",
        )


def test_writer_rejects_cross_repository_pr_head():
    proposal, authorization = setup_objects()
    transport = FakeTransport()
    original = transport.__call__

    def fork(*, method, url, headers, body, timeout):
        if url.endswith("/pulls/7"):
            return 200, {}, json.dumps({
                "state": "open",
                "head": {"ref": "feature-fix", "sha": HEAD,
                         "repo": {"full_name": "contributor/repo"}},
                "base": {"ref": "main"},
            }).encode()
        return original(method=method, url=url, headers=headers, body=body, timeout=timeout)

    writer = AuthorizedGitHubBranchWriter("host-token", transport=fork)
    with pytest.raises(GitHubWriteError, match="cross-repository"):
        writer.apply(
            repository="org/repo", pr_number=7, expected_head_sha=HEAD,
            proposal=proposal, authorization=authorization,
            file_contents={PATH: AFTER}, now=NOW, commit_message="Fix regression",
        )


def test_writer_rejects_custom_repository_default_branch():
    proposal, authorization = setup_objects()
    transport = FakeTransport()
    original = transport.__call__

    def custom_default(*, method, url, headers, body, timeout):
        if url == "https://api.github.com/repos/org/repo":
            return 200, {}, json.dumps({"default_branch": "trunk"}).encode()
        if url.endswith("/pulls/7"):
            return 200, {}, json.dumps({
                "state": "open",
                "head": {"ref": "trunk", "sha": HEAD,
                         "repo": {"full_name": "org/repo"}},
                "base": {"ref": "release"},
            }).encode()
        return original(method=method, url=url, headers=headers, body=body, timeout=timeout)

    writer = AuthorizedGitHubBranchWriter("host-token", transport=custom_default)
    with pytest.raises(GitHubWriteError, match="repository default branch"):
        writer.apply(
            repository="org/repo", pr_number=7, expected_head_sha=HEAD,
            proposal=proposal, authorization=authorization,
            file_contents={PATH: AFTER}, now=NOW, commit_message="Fix regression",
        )
