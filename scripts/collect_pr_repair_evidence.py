#!/usr/bin/env python3
"""Collect read-only, exact-HEAD GitHub evidence for an IMIA PR repair agent.

The collector never edits repository state. Missing jobs/logs remain explicit
INCONCLUSIVE evidence; they are never translated into a test failure or pass.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

API = "https://api.github.com"
SECRET_PATTERNS = (
    re.compile(r"(?i)(token|password|secret|authorization)(\s*[:=]\s*)(?:Bearer\s+)?[^\s,;]+"),
    re.compile(r"(?i)Bearer\s+[A-Za-z0-9._~+/=-]+"),
)


def redact(value: str) -> str:
    result = value
    for pattern in SECRET_PATTERNS:
        result = pattern.sub(lambda m: (m.group(1) + m.group(2) + "[REDACTED]") if m.lastindex and m.lastindex >= 2 else "Bearer [REDACTED]", result)
    return result


class GitHubReader:
    def __init__(self, token: str, api_url: str = API):
        self.token = token
        self.api_url = api_url.rstrip("/")

    def get(self, path: str) -> dict[str, Any]:
        # Never forward the bearer token to a URL derived from API response data.
        # All requests are constructed as repository-scoped relative API paths.
        if not isinstance(path, str) or not path.startswith("/") or path.startswith("//"):
            raise ValueError("GitHub API path must be an absolute-path reference")
        url = self.api_url + path
        request = urllib.request.Request(
            url,
            headers={
                "Accept": "application/vnd.github+json",
                "Authorization": f"Bearer {self.token}",
                "X-GitHub-Api-Version": "2022-11-28",
                "User-Agent": "IMIA-PR-Repair-Evidence-Collector",
            },
        )
        with urllib.request.urlopen(request, timeout=30) as response:
            payload = json.load(response)
        if not isinstance(payload, dict):
            raise ValueError(f"expected JSON object from {url}")
        return payload

    def pages(self, path: str, key: str) -> list[dict[str, Any]]:
        records: list[dict[str, Any]] = []
        page = 1
        while True:
            separator = "&" if "?" in path else "?"
            payload = self.get(f"{path}{separator}per_page=100&page={page}")
            rows = payload.get(key)
            if not isinstance(rows, list):
                raise ValueError(f"{key} missing or not an array")
            records.extend(row for row in rows if isinstance(row, dict))
            if len(rows) < 100:
                return records
            page += 1
            if page > 100:
                raise ValueError("pagination limit exceeded")


def classify_run(
    run: dict[str, Any],
    jobs: list[dict[str, Any]],
    jobs_error: str | None,
    expected_sha: str | None = None,
) -> str:
    if expected_sha and run.get("head_sha") != expected_sha:
        return "STALE_RUN_NOT_FOR_TARGET_HEAD"
    conclusion = run.get("conclusion")
    if conclusion == "success":
        return "WORKFLOW_SUCCEEDED_SCOPE_LIMITED"
    if conclusion in {"failure", "timed_out", "startup_failure", "action_required"}:
        if jobs_error:
            return "FAILED_WORKFLOW_JOB_EVIDENCE_UNAVAILABLE"
        if not jobs:
            return "FAILED_WORKFLOW_NO_JOBS_REPORTED"
        if any(job.get("conclusion") == "failure" for job in jobs):
            return "FAILED_JOB_REPORTED"
        return "FAILED_WORKFLOW_CAUSE_NOT_ESTABLISHED"
    if conclusion == "cancelled":
        return "CANCELLED"
    if run.get("status") != "completed":
        return "PENDING"
    return "INCONCLUSIVE"

def collect(repo: str, number: int, reader: GitHubReader) -> dict[str, Any]:
    repository_parts = repo.split("/")
    if (
        len(repository_parts) != 2
        or any(
            part in {"", ".", ".."}
            or part.endswith(".")
            or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*", part)
            for part in repository_parts
        )
    ):
        raise ValueError("repository must be a safe owner/name pair")
    if number <= 0:
        raise ValueError("pull request number must be positive")

    pr = reader.get(f"/repos/{repo}/pulls/{number}")
    head = pr.get("head") or {}
    base = pr.get("base") or {}
    sha = head.get("sha")
    if not isinstance(sha, str) or not re.fullmatch(r"[0-9a-f]{40}", sha):
        raise ValueError("PR head SHA is missing or invalid")

    check_runs = reader.pages(f"/repos/{repo}/commits/{sha}/check-runs", "check_runs")

    workflow_ids: dict[int, dict[str, Any]] = {}
    for check in check_runs:
        details = check.get("details_url", "")
        match = re.search(r"/actions/runs/(\d+)", details)
        if match:
            workflow_ids[int(match.group(1))] = {
                "check_name": check.get("name"),
                "check_status": check.get("status"),
                "check_conclusion": check.get("conclusion"),
                "details_url": details,
            }

    workflows = []
    for run_id, linked_checks in sorted(workflow_ids.items()):
        run_error = None
        jobs_error = None
        try:
            run = reader.get(f"/repos/{repo}/actions/runs/{run_id}")
        except Exception as exc:
            run = {"id": run_id, "status": "unknown", "conclusion": None}
            run_error = f"{type(exc).__name__}: {exc}"
        try:
            jobs = reader.pages(f"/repos/{repo}/actions/runs/{run_id}/jobs", "jobs")
        except Exception as exc:
            jobs = []
            jobs_error = f"{type(exc).__name__}: {exc}"
        workflows.append({
            "run_id": run_id,
            "name": run.get("name"),
            "html_url": run.get("html_url"),
            "head_sha": run.get("head_sha"),
            "status": run.get("status"),
            "conclusion": run.get("conclusion"),
            "run_error": run_error,
            "jobs": [{
                "id": job.get("id"),
                "name": job.get("name"),
                "status": job.get("status"),
                "conclusion": job.get("conclusion"),
                "html_url": job.get("html_url"),
                "steps": [{
                    "name": step.get("name"),
                    "number": step.get("number"),
                    "status": step.get("status"),
                    "conclusion": step.get("conclusion"),
                } for step in job.get("steps", []) if isinstance(step, dict)],
            } for job in jobs],
            "jobs_error": jobs_error,
            "workflow_head_matches_target": run.get("head_sha") == sha,
            "classification": ("WORKFLOW_RUN_EVIDENCE_UNAVAILABLE" if run_error else classify_run(run, jobs, jobs_error, sha)),
            "linked_checks": linked_checks,
        })

    return {
        "schema_version": "imia.pr_repair_evidence.v1",
        "recorded_at_utc": datetime.now(timezone.utc).isoformat(),
        "repository": repo,
        "pull_request": {
            "number": number,
            "url": pr.get("html_url"),
            "state": pr.get("state"),
            "draft": pr.get("draft"),
            "merged": pr.get("merged"),
            "base_ref": base.get("ref"),
            "base_sha": base.get("sha"),
            "head_ref": head.get("ref"),
            "head_sha": sha,
        },
        "check_runs": [{
            "id": item.get("id"),
            "name": item.get("name"),
            "status": item.get("status"),
            "conclusion": item.get("conclusion"),
            "details_url": item.get("details_url"),
            "output": item.get("output"),
        } for item in check_runs if isinstance(item, dict)],
        "workflow_runs": workflows,
        "decision": {
            "status": "DIAGNOSIS_REQUIRED",
            "root_cause": "NOT_ESTABLISHED",
            "patch_authorized": False,
            "merge_authorized": False,
            "note": "This packet is read-only provenance and job evidence. A workflow failure without an actionable failed job/step is not a diagnosed code failure.",
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    parser.add_argument("--pr", required=True, type=int)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    token = os.environ.get("GITHUB_TOKEN")
    if not token:
        parser.error("GITHUB_TOKEN is required")
    try:
        packet = collect(args.repo, args.pr, GitHubReader(token))
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(packet, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    except (OSError, ValueError, urllib.error.URLError) as exc:
        print(f"evidence collection failed: {redact(str(exc))}", file=sys.stderr)
        return 2
    print(f"PR_REPAIR_EVIDENCE_WRITTEN {args.output} head={packet['pull_request']['head_sha']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
