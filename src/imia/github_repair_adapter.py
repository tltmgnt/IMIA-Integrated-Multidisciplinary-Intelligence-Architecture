"""Least-privilege GitHub REST adapter for PR repair observation."""
from __future__ import annotations

import json
import re
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Mapping
from typing import Any

from .github_repair_workflow import CheckSnapshot, GitHubWorkflowError, PullRequestSnapshot

_API = "https://api.github.com"
_REPOSITORY = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]*/[A-Za-z0-9][A-Za-z0-9_.-]*$")
_RUN_ID = re.compile(r"/actions/runs/(\d+)(?:/|$)")
_SECRET_PATTERNS = (
    (re.compile(r"(?i)(authorization\s*[:=]\s*bearer\s+)\S+"), r"\1[REDACTED]"),
    (re.compile(r"(?i)((?:token|password|secret|api[_-]?key)\s*[:=]\s*)\S+"), r"\1[REDACTED]"),
    (re.compile(r"(?i)bearer\s+[A-Za-z0-9._~+/=-]+"), "Bearer [REDACTED]"),
)


def _redact(text: str) -> str:
    for pattern, replacement in _SECRET_PATTERNS:
        text = pattern.sub(replacement, text)
    return text[:12_000]


class GitHubRESTReadOnlyAdapter:
    """Read-only GitHub adapter; no comments, commits, pushes, approvals or merges."""

    def __init__(self, token: str, *, api_url: str = _API,
                 timeout_seconds: float = 30.0, max_log_bytes: int = 2_000_000,
                 transport=None) -> None:
        parsed = urllib.parse.urlsplit(api_url)
        if parsed.scheme != "https" or not parsed.netloc or parsed.username or parsed.password:
            raise ValueError("GitHub API endpoint must be HTTPS without embedded credentials")
        if parsed.query or parsed.fragment:
            raise ValueError("GitHub API endpoint cannot contain query or fragment")
        if not isinstance(token, str) or not token.strip():
            raise ValueError("GitHub read token is required")
        if not 1 <= timeout_seconds <= 120:
            raise ValueError("timeout_seconds must be between 1 and 120")
        if not 1024 <= max_log_bytes <= 10_000_000:
            raise ValueError("max_log_bytes must be between 1 KB and 10 MB")
        self._token, self._api_url = token, api_url.rstrip("/")
        self._timeout, self._max_log_bytes = timeout_seconds, max_log_bytes
        self._transport = transport or self._urllib_transport

    @staticmethod
    def _urllib_transport(*, url: str, headers: dict[str, str],
                          timeout: float, max_bytes: int):
        class RejectRedirects(urllib.request.HTTPRedirectHandler):
            def redirect_request(self, request, fp, code, msg, response_headers, new_url):
                return None

        opener = urllib.request.build_opener(RejectRedirects())
        request = urllib.request.Request(url, headers=headers, method="GET")
        try:
            with opener.open(request, timeout=timeout) as response:
                return response.status, dict(response.headers.items()), response.read(max_bytes + 1)
        except urllib.error.HTTPError as exc:
            return exc.code, dict(exc.headers.items()), exc.read(max_bytes + 1)
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            raise GitHubWorkflowError(f"GitHub transport failed: {type(exc).__name__}") from exc

    def _headers(self, authenticated: bool = True) -> dict[str, str]:
        result = {"Accept": "application/vnd.github+json",
                  "X-GitHub-Api-Version": "2022-11-28",
                  "User-Agent": "IMIA-PR-Repair-ReadOnly-Adapter"}
        if authenticated:
            result["Authorization"] = f"Bearer {self._token}"
        return result

    def _api_get(self, path: str, max_bytes: int = 2_000_000) -> dict[str, Any]:
        if not isinstance(path, str) or not path.startswith("/") or path.startswith("//"):
            raise GitHubWorkflowError("GitHub API path must be repository-relative")
        status, _, body = self._transport(
            url=self._api_url + path, headers=self._headers(),
            timeout=self._timeout, max_bytes=max_bytes)
        if len(body) > max_bytes:
            raise GitHubWorkflowError("GitHub response exceeded configured byte limit")
        if status != 200:
            raise GitHubWorkflowError(f"GitHub API returned HTTP {status}")
        try:
            value = json.loads(body)
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise GitHubWorkflowError("GitHub API returned invalid JSON") from exc
        if not isinstance(value, dict):
            raise GitHubWorkflowError("GitHub API response must be a JSON object")
        return value

    def _pages(self, path: str, key: str) -> list[dict[str, Any]]:
        result = []
        for page in range(1, 101):
            separator = "&" if "?" in path else "?"
            payload = self._api_get(f"{path}{separator}per_page=100&page={page}")
            batch = payload.get(key)
            if not isinstance(batch, list):
                raise GitHubWorkflowError(f"GitHub response omitted {key} array")
            result.extend(row for row in batch if isinstance(row, dict))
            if len(batch) < 100:
                return result
        raise GitHubWorkflowError("GitHub pagination limit exceeded")

    @staticmethod
    def _repo(repository: str) -> str:
        if not isinstance(repository, str) or not _REPOSITORY.fullmatch(repository):
            raise GitHubWorkflowError("repository must be a safe owner/name pair")
        return repository

    def get_pull_request(self, repository: str, number: int) -> PullRequestSnapshot:
        repo = self._repo(repository)
        if type(number) is not int or number <= 0:
            raise GitHubWorkflowError("pull request number must be positive")
        pr = self._api_get(f"/repos/{repo}/pulls/{number}")
        try:
            return PullRequestSnapshot(repo, number, pr["state"], pr["base"]["sha"],
                                       pr["head"]["sha"], pr["head"]["ref"], pr.get("mergeable"))
        except (KeyError, TypeError) as exc:
            raise GitHubWorkflowError("GitHub PR response is missing required identity fields") from exc

    def _jobs_for_run(self, repo: str, run_id: int) -> list[dict[str, Any]]:
        return self._pages(f"/repos/{repo}/actions/runs/{run_id}/jobs", "jobs")

    def get_check_runs(self, repository: str, head_sha: str) -> tuple[CheckSnapshot, ...]:
        repo = self._repo(repository)
        if not re.fullmatch(r"[0-9a-f]{40}", head_sha or ""):
            raise GitHubWorkflowError("head SHA must be a full lowercase commit SHA")
        checks = self._pages(f"/repos/{repo}/commits/{head_sha}/check-runs", "check_runs")
        cache: dict[int, list[dict[str, Any]]] = {}
        result = []
        for check in checks:
            name, status = check.get("name"), check.get("status")
            conclusion, observed_sha, check_id = check.get("conclusion"), check.get("head_sha"), check.get("id")
            if not isinstance(name, str) or not name or type(check_id) is not int:
                raise GitHubWorkflowError("check run is missing name or numeric identity")
            if not isinstance(observed_sha, str):
                raise GitHubWorkflowError(f"check run {name} is missing head SHA")
            job_id = None
            output = check.get("output")
            diagnostics = []
            if isinstance(output, Mapping):
                diagnostics = [output[k].strip() for k in ("title", "summary", "text")
                               if isinstance(output.get(k), str) and output[k].strip()]
            if status == "completed" and conclusion == "failure":
                details = check.get("details_url") or ""
                match = _RUN_ID.search(details) if isinstance(details, str) else None
                if match:
                    run_id = int(match.group(1))
                    if run_id not in cache:
                        cache[run_id] = self._jobs_for_run(repo, run_id)
                    failed = [job for job in cache[run_id] if job.get("conclusion") == "failure"]
                    named = [job for job in failed if job.get("name") == name]
                    candidates = named or (failed if len(failed) == 1 else [])
                    if len(candidates) == 1 and type(candidates[0].get("id")) is int:
                        job_id = str(candidates[0]["id"])
            result.append(CheckSnapshot(
                name, status if isinstance(status, str) else "unknown",
                conclusion if isinstance(conclusion, str) else None, observed_sha,
                str(check_id), job_id=job_id,
                diagnostic=_redact("\n".join(diagnostics)) if diagnostics else None))
        return tuple(result)

    def get_job_log(self, repository: str, job_id: str) -> str:
        repo = self._repo(repository)
        if not isinstance(job_id, str) or not re.fullmatch(r"[0-9]+", job_id):
            raise GitHubWorkflowError("job ID must be numeric")
        status, headers, body = self._transport(
            url=f"{self._api_url}/repos/{repo}/actions/jobs/{job_id}/logs",
            headers=self._headers(), timeout=self._timeout, max_bytes=1024)
        if status in {301, 302, 303, 307, 308}:
            location = headers.get("Location") or headers.get("location")
            parsed = urllib.parse.urlsplit(location or "")
            if parsed.scheme != "https" or not parsed.netloc or parsed.username or parsed.password:
                raise GitHubWorkflowError("GitHub job-log redirect is not a safe HTTPS URL")
            status, _, body = self._transport(
                url=location, headers=self._headers(authenticated=False),
                timeout=self._timeout, max_bytes=self._max_log_bytes)
        elif status != 200:
            raise GitHubWorkflowError(f"GitHub job-log endpoint returned HTTP {status}")
        if status != 200 or len(body) > self._max_log_bytes:
            raise GitHubWorkflowError("job log unavailable or exceeded configured byte limit")
        return _redact(body.decode("utf-8", errors="replace"))

    def upsert_pull_request_comment(self, repository: str, number: int,
                                    marker: str, body: str) -> str:
        raise GitHubWorkflowError(
            "read-only adapter cannot post comments; configure a separately authorized writer")
