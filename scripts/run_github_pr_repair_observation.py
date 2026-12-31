#!/usr/bin/env python3
"""Run a read-only, append-only GitHub PR repair observation."""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

from imia.github_repair_adapter import GitHubRESTReadOnlyAdapter
from imia.github_repair_workflow import (
    GitHubWorkflowError,
    WorkflowPolicy,
    run_github_repair_observation,
)
from imia.research_event_store import ResearchEventStore


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", required=True, help="owner/name")
    parser.add_argument("--pr", required=True, type=int)
    parser.add_argument("--required-check", action="append", required=True,
                        help="required check name; repeat for each required check")
    parser.add_argument("--session", required=True, help="append-only event-store session ID")
    parser.add_argument("--workflow-id", required=True, help="stable observation workflow ID")
    parser.add_argument("--event-store", required=True, type=Path)
    args = parser.parse_args()
    token = os.environ.get("GITHUB_TOKEN")
    if not token:
        parser.error("GITHUB_TOKEN must contain a read-only GitHub token")
    try:
        report = run_github_repair_observation(
            github=GitHubRESTReadOnlyAdapter(token),
            event_store=ResearchEventStore(args.event_store),
            session_id=args.session,
            repository=args.repo,
            pr_number=args.pr,
            workflow_id=args.workflow_id,
            policy=WorkflowPolicy(tuple(args.required_check)),
        )
    except (GitHubWorkflowError, OSError, ValueError) as exc:
        print(json.dumps({
            "status": "BLOCKED",
            "error_type": type(exc).__name__,
            "error": str(exc),
            "patch_authorized": False,
            "merge_authorized": False,
        }, sort_keys=True), file=sys.stderr)
        return 2
    print(json.dumps(report.to_dict(), sort_keys=True, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
