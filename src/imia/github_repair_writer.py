"""Host-authorized, fast-forward-only GitHub PR branch writer.

This adapter is deliberately separate from the read-only observation adapter.
It updates only an open PR's existing head branch, never creates/merges PRs,
and fails closed on stale PR heads, file-content drift, or non-fast-forward
branch updates. The host supplies authorization and keeps the token out of
model/sandbox contexts.
"""
from __future__ import annotations

import base64
import difflib
import hashlib
import json
import re
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Mapping
from typing import Any, Callable

from .pr_repair_orchestrator import HostAuthorization, PatchProposal, validate_proposal

_REPOSITORY = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]*/[A-Za-z0-9][A-Za-z0-9_.-]*$")
_SHA = re.compile(r"^[0-9a-f]{40}$")
_FORBIDDEN_BRANCH = {"main", "master", "develop"}


class GitHubWriteError(RuntimeError):
    """Authorized GitHub branch mutation failed closed."""


class AuthorizedGitHubBranchWriter:
    """Write a validated patch to an existing open PR head branch only.

    GitHub's non-forced ref update is the concurrency guard: the candidate
    commit is parented to the expected head, so an intervening branch advance
    makes the update non-fast-forward and GitHub rejects it. This is not a
    general-purpose compare-and-swap primitive and must not be used for main.
    """

    def __init__(
        self,
        token: str,
        *,
        api_url: str = "https://api.github.com",
        timeout_seconds: float = 30.0,
        transport: Callable[..., tuple[int, Mapping[str, str], bytes]] | None = None,
    ) -> None:
        parsed = urllib.parse.urlsplit(api_url)
        if parsed.scheme != "https" or not parsed.netloc or parsed.username or parsed.password:
            raise ValueError("GitHub API endpoint must be HTTPS without embedded credentials")
        if parsed.query or parsed.fragment:
            raise ValueError("GitHub API endpoint cannot contain query or fragment")
        if not isinstance(token, str) or not token.strip():
            raise ValueError("host-held GitHub write token is required")
        if not 1 <= timeout_seconds <= 120:
            raise ValueError("timeout_seconds must be between 1 and 120")
        self._token = token
        self._api_url = api_url.rstrip("/")
        self._timeout = timeout_seconds
        self._transport = transport or self._urllib_transport

    @staticmethod
    def _urllib_transport(*, method: str, url: str, headers: dict[str, str],
                          body: bytes | None, timeout: float):
        class RejectRedirects(urllib.request.HTTPRedirectHandler):
            def redirect_request(self, request, fp, code, msg, response_headers, new_url):
                return None

        request = urllib.request.Request(url, data=body, headers=headers, method=method)
        opener = urllib.request.build_opener(RejectRedirects())
        try:
            with opener.open(request, timeout=timeout) as response:
                return response.status, dict(response.headers.items()), response.read(2_000_001)
        except urllib.error.HTTPError as exc:
            return exc.code, dict(exc.headers.items()), exc.read(2_000_001)
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            raise GitHubWriteError(f"GitHub transport failed: {type(exc).__name__}") from exc

    def _request(self, method: str, path: str, payload: dict[str, Any] | None = None,
                 *, expected: tuple[int, ...] = (200,)) -> dict[str, Any]:
        if not path.startswith("/") or path.startswith("//"):
            raise GitHubWriteError("API path must be repository-relative")
        body = None if payload is None else json.dumps(
            payload, sort_keys=True, separators=(",", ":"), allow_nan=False
        ).encode("utf-8")
        headers = {
            "Accept": "application/vnd.github+json",
            "Authorization": f"Bearer {self._token}",
            "Content-Type": "application/json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "IMIA-Authorized-PR-Branch-Writer",
        }
        status, _, raw = self._transport(
            method=method, url=self._api_url + path, headers=headers,
            body=body, timeout=self._timeout,
        )
        if len(raw) > 2_000_000:
            raise GitHubWriteError("GitHub response exceeded 2 MB")
        if status not in expected:
            raise GitHubWriteError(f"GitHub {method} returned HTTP {status}")
        if not raw:
            return {}
        try:
            value = json.loads(raw)
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise GitHubWriteError("GitHub returned invalid JSON") from exc
        if not isinstance(value, dict):
            raise GitHubWriteError("GitHub response must be a JSON object")
        return value

    @staticmethod
    def _repo(repository: str) -> str:
        if not isinstance(repository, str) or not _REPOSITORY.fullmatch(repository):
            raise GitHubWriteError("repository must be a safe owner/name pair")
        return repository

    @staticmethod
    def _encoded_path(path: str) -> str:
        return "/".join(urllib.parse.quote(part, safe="") for part in path.split("/"))

    @staticmethod
    def _line_counts(before: str, after: str) -> tuple[int, int]:
        diff = difflib.ndiff(before.splitlines(), after.splitlines())
        additions = deletions = 0
        for line in diff:
            if line.startswith("+ "):
                additions += 1
            elif line.startswith("- "):
                deletions += 1
        return additions, deletions

    def _read_text_file(self, repository: str, path: str, head_sha: str) -> str:
        encoded = self._encoded_path(path)
        item = self._request(
            "GET", f"/repos/{repository}/contents/{encoded}?ref={head_sha}"
        )
        if item.get("type") != "file" or item.get("encoding") != "base64":
            raise GitHubWriteError(f"authorized target is not a base64 text file: {path}")
        try:
            raw = base64.b64decode(item["content"], validate=False)
            return raw.decode("utf-8")
        except (KeyError, ValueError, UnicodeDecodeError) as exc:
            raise GitHubWriteError(f"cannot safely decode current file: {path}") from exc

    def apply(
        self,
        *,
        repository: str,
        pr_number: int,
        expected_head_sha: str,
        proposal: PatchProposal,
        authorization: HostAuthorization,
        file_contents: Mapping[str, str],
        now: str,
        commit_message: str,
    ) -> dict[str, Any]:
        """Validate and apply UTF-8 replacements to the authorized PR head branch."""
        repo = self._repo(repository)
        if type(pr_number) is not int or pr_number <= 0:
            raise GitHubWriteError("pull request number must be positive")
        if not isinstance(expected_head_sha, str) or not _SHA.fullmatch(expected_head_sha):
            raise GitHubWriteError("expected head must be a full lowercase commit SHA")
        if proposal.base_sha != expected_head_sha:
            raise GitHubWriteError("proposal is not bound to expected PR head")
        if not isinstance(commit_message, str) or not commit_message.strip():
            raise GitHubWriteError("commit message is required")
        if not isinstance(file_contents, Mapping) or set(file_contents) != {
            item.path for item in proposal.files
        }:
            raise GitHubWriteError("file contents must exactly match the authorized proposal paths")
        if any(not isinstance(value, str) for value in file_contents.values()):
            raise GitHubWriteError("only UTF-8 text file replacements are supported")

        validate_proposal(proposal, authorization, now=now)
        if authorization.repository != repo or authorization.pr_number != pr_number:
            raise GitHubWriteError("authorization target differs from requested PR")

        pr = self._request("GET", f"/repos/{repo}/pulls/{pr_number}")
        try:
            branch = pr["head"]["ref"]
            pr_head = pr["head"]["sha"]
            pr_state = pr["state"]
            base_branch = pr["base"]["ref"]
            head_repository = pr["head"]["repo"]["full_name"]
        except (KeyError, TypeError) as exc:
            raise GitHubWriteError("PR response omitted required head/base identity") from exc
        if pr_state != "open":
            raise GitHubWriteError("only open pull requests can receive repair commits")
        if head_repository != repo:
            raise GitHubWriteError("cross-repository PR heads require a separately authorized fork writer")
        if pr_head != expected_head_sha:
            raise GitHubWriteError("PR head changed; re-observe and re-authorize")
        repository_info = self._request("GET", f"/repos/{repo}")
        default_branch = repository_info.get("default_branch")
        if not isinstance(branch, str) or not branch or branch.lower() in _FORBIDDEN_BRANCH:
            raise GitHubWriteError("refusing to write a protected/default branch")
        if branch == default_branch:
            raise GitHubWriteError("refusing to write the repository default branch")
        if branch == base_branch:
            raise GitHubWriteError("PR head branch cannot equal its base branch")

        current_ref = self._request("GET", f"/repos/{repo}/git/ref/heads/{urllib.parse.quote(branch, safe='')}")
        if current_ref.get("object", {}).get("sha") != expected_head_sha:
            raise GitHubWriteError("PR branch ref does not match the expected head")

        tree_entries = []
        for patch_file in proposal.files:
            path = patch_file.path
            before = self._read_text_file(repo, path, expected_head_sha)
            after = file_contents[path]
            before_digest = hashlib.sha256(before.encode("utf-8")).hexdigest()
            after_digest = hashlib.sha256(after.encode("utf-8")).hexdigest()
            if before_digest != patch_file.before_sha256:
                raise GitHubWriteError(f"current file content drifted: {path}")
            if after_digest != patch_file.after_sha256:
                raise GitHubWriteError(f"proposed content digest mismatch: {path}")
            additions, deletions = self._line_counts(before, after)
            if (additions, deletions) != (patch_file.additions, patch_file.deletions):
                raise GitHubWriteError(f"proposed diff statistics mismatch: {path}")
            blob = self._request(
                "POST", f"/repos/{repo}/git/blobs",
                {"content": after, "encoding": "utf-8"}, expected=(201,),
            )
            blob_sha = blob.get("sha")
            if not isinstance(blob_sha, str) or not _SHA.fullmatch(blob_sha):
                raise GitHubWriteError("GitHub did not return a valid blob SHA")
            tree_entries.append({"path": path, "mode": "100644", "type": "blob", "sha": blob_sha})

        parent = self._request("GET", f"/repos/{repo}/git/commits/{expected_head_sha}")
        base_tree = parent.get("tree", {}).get("sha")
        if not isinstance(base_tree, str) or not _SHA.fullmatch(base_tree):
            raise GitHubWriteError("expected head commit omitted its tree SHA")
        tree = self._request(
            "POST", f"/repos/{repo}/git/trees",
            {"base_tree": base_tree, "tree": tree_entries}, expected=(201,),
        )
        tree_sha = tree.get("sha")
        if not isinstance(tree_sha, str) or not _SHA.fullmatch(tree_sha):
            raise GitHubWriteError("GitHub did not return a valid tree SHA")
        commit = self._request(
            "POST", f"/repos/{repo}/git/commits",
            {"message": commit_message, "tree": tree_sha, "parents": [expected_head_sha]},
            expected=(201,),
        )
        candidate_sha = commit.get("sha")
        if not isinstance(candidate_sha, str) or not _SHA.fullmatch(candidate_sha):
            raise GitHubWriteError("GitHub did not return a valid candidate commit SHA")

        # Re-read both PR and ref immediately before the only mutable operation.
        latest_pr = self._request("GET", f"/repos/{repo}/pulls/{pr_number}")
        latest_ref = self._request(
            "GET", f"/repos/{repo}/git/ref/heads/{urllib.parse.quote(branch, safe='')}"
        )
        if (latest_pr.get("state") != "open"
                or latest_pr.get("head", {}).get("sha") != expected_head_sha
                or latest_ref.get("object", {}).get("sha") != expected_head_sha):
            raise GitHubWriteError("PR or branch head drifted before ref update")
        self._request(
            "PATCH", f"/repos/{repo}/git/refs/heads/{urllib.parse.quote(branch, safe='')}",
            {"sha": candidate_sha, "force": False}, expected=(200,),
        )
        final_ref = self._request(
            "GET", f"/repos/{repo}/git/ref/heads/{urllib.parse.quote(branch, safe='')}"
        )
        if final_ref.get("object", {}).get("sha") != candidate_sha:
            raise GitHubWriteError("post-write branch ref does not match candidate commit")
        return {
            "status": "COMMITTED_TO_PR_BRANCH",
            "repository": repo,
            "pr_number": pr_number,
            "branch": branch,
            "parent_sha": expected_head_sha,
            "candidate_sha": candidate_sha,
            "changed_paths": sorted(file_contents),
            "merge_performed": False,
            "approval_performed": False,
            "default_branch_modified": False,
        }
