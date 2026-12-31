#!/usr/bin/env python3
"""Read-only GitHub observer and runner for the IMIA PR 1191–1201 campaign."""
from __future__ import annotations

import argparse
import json
import os
import sys
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen

from imia.pr_repair_campaign import (
    CheckObservation,
    PRObservation,
    PRRepairCampaignAgent,
)


class GitHubRESTObserver:
    """Minimal read-only GitHub REST adapter; accepts API-relative paths only."""

    def __init__(self, repository: str, token: str):
        self.repository = repository
        self.token = token

    def _get(self, path: str, *, optional: bool = False):
        if not path.startswith("/") or path.startswith("//") or "://" in path:
            raise ValueError("GitHub API path must be relative")
        request = Request(
            "https://api.github.com" + path,
            headers={
                "Accept": "application/vnd.github+json",
                "Authorization": f"Bearer {self.token}",
                "X-GitHub-Api-Version": "2022-11-28",
                "User-Agent": "IMIA-PR-Repair-Campaign-Agent",
            },
        )
        try:
            with urlopen(request, timeout=30) as response:
                raw = response.read(8_000_001)
        except HTTPError as exc:
            if optional and exc.code in {403, 404}:
                return None
            raise RuntimeError(f"GitHub read failed for {path}: HTTP {exc.code}") from exc
        except (URLError, TimeoutError) as exc:
            raise RuntimeError(f"GitHub read failed for {path}: {type(exc).__name__}") from exc
        if len(raw) > 8_000_000:
            raise RuntimeError("GitHub API response exceeded size limit")
        return json.loads(raw)

    def observe(self, repository: str, pr_number: int) -> PRObservation:
        if repository != self.repository:
            raise ValueError("observer repository mismatch")
        pr = self._get(f"/repos/{repository}/pulls/{pr_number}")
        head_sha = pr["head"]["sha"]
        check_data = self._get(
            f"/repos/{repository}/commits/{head_sha}/check-runs?per_page=100"
        )
        checks = []
        for item in check_data.get("check_runs", []):
            checks.append(CheckObservation(
                name=item.get("name", ""),
                head_sha=item.get("head_sha", ""),
                status=item.get("status", ""),
                conclusion=item.get("conclusion"),
                run_id=str(item.get("check_suite", {}).get("id", "")) or None,
                job_id=str(item.get("id", "")) or None,
                # Log content is not fetched by this read-only metadata pass.
                # A failure therefore remains in diagnosis until logs are collected.
                log_digest=None,
            ))
        reviews = self._get(f"/repos/{repository}/pulls/{pr_number}/reviews?per_page=100")
        protection = self._get(
            f"/repos/{repository}/branches/{quote(pr['base']['ref'], safe='')}/protection/required_status_checks",
            optional=True,
        )
        required_checks = () if not protection else tuple(sorted(set(
            protection.get("contexts", [])
            + [item.get("context", "") for item in protection.get("checks", []) if item.get("context")]
        )))
        latest_by_reviewer = {}
        for review in sorted(reviews, key=lambda value: value.get("submitted_at") or ""):
            reviewer = review.get("user", {}).get("login")
            if reviewer:
                latest_by_reviewer[reviewer] = review
        approved = any(
            review.get("state") == "APPROVED"
            and review.get("commit_id") == head_sha
            and reviewer != pr.get("user", {}).get("login")
            for reviewer, review in latest_by_reviewer.items()
        )
        merged_at = pr.get("merged_at")
        merge_sha = pr.get("merge_commit_sha") if merged_at else None
        return PRObservation(
            repository=repository,
            number=pr_number,
            state=pr.get("state", ""),
            head_sha=head_sha,
            base_sha=pr["base"]["sha"],
            merged_at=merged_at,
            merge_sha=merge_sha,
            draft=bool(pr.get("draft", False)),
            checks=tuple(checks),
            required_checks=required_checks,
            independent_review=("APPROVAL_PRESENT_NOT_INDEPENDENCE_PROVEN" if approved else "NOT_PROVIDED"),
        )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repository", default="tltmgnt/IMIA-Integrated-Multidisciplinary-Intelligence-Architecture")
    parser.add_argument("--output", default="pr-repair-campaign-1191-1201.json")
    args = parser.parse_args()
    token = os.environ.get("GITHUB_TOKEN")
    if not token:
        parser.error("GITHUB_TOKEN is required (read-only repository and Actions access)")
    report = PRRepairCampaignAgent(
        args.repository, GitHubRESTObserver(args.repository, token)
    ).run()
    rendered = json.dumps(report.to_dict(), indent=2, sort_keys=True) + "\n"
    with open(args.output, "w", encoding="utf-8") as stream:
        stream.write(rendered)
    print(rendered, end="")
    # A report containing unresolved evidence gaps is a successful audit run,
    # not a successful repair campaign. Exit 2 makes automation surface the gap.
    return 2 if report.blocked_count else 0


if __name__ == "__main__":
    sys.exit(main())
