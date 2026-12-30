"""Rank repository validation and integration risks from an explicit GitHub snapshot.

This module consumes caller-supplied metadata. It does not query GitHub, infer
mathematical validity, or authenticate workflow evidence.
"""
from __future__ import annotations

from collections import defaultdict
from collections.abc import Mapping
from typing import Any

SCHEMA = "imia.validation-failure-snapshot.v1"
PRIORITY_ORDER = {"P0": 0, "P1": 1, "P2": 2, "P3": 3}


def _valid_sha(value: Any) -> bool:
    return (
        isinstance(value, str)
        and len(value) in {40, 64}
        and all(character in "0123456789abcdef" for character in value)
    )


def evaluate_validation_failure_points(snapshot: Mapping[str, Any]) -> dict[str, Any]:
    """Return a deterministic, severity-ranked list of repository failure points.

    Workflow evidence is current only when its head_sha exactly matches the PR head.
    A clean check on another commit is not accepted as current-head CI.
    """
    if not isinstance(snapshot, Mapping):
        raise TypeError("snapshot must be a mapping")

    errors: list[str] = []
    if snapshot.get("schema") != SCHEMA:
        errors.append("SNAPSHOT_SCHEMA_INVALID")
    repository = snapshot.get("repository")
    default_branch = snapshot.get("default_branch")
    default_sha = snapshot.get("default_branch_sha")
    if not isinstance(repository, str) or not repository.strip():
        errors.append("REPOSITORY_MISSING")
    if not isinstance(default_branch, str) or not default_branch.strip():
        errors.append("DEFAULT_BRANCH_MISSING")
    if not _valid_sha(default_sha):
        errors.append("DEFAULT_BRANCH_SHA_INVALID")

    branch_heads = snapshot.get("branch_heads", {})
    if not isinstance(branch_heads, Mapping):
        errors.append("BRANCH_HEADS_INVALID")
        branch_heads = {}
    prs = snapshot.get("pull_requests", [])
    if not isinstance(prs, list):
        errors.append("PULL_REQUESTS_INVALID")
        prs = []
    integrations = snapshot.get("integration_gaps", [])
    if not isinstance(integrations, list):
        errors.append("INTEGRATION_GAPS_INVALID")
        integrations = []

    findings: list[dict[str, Any]] = []
    workstreams: dict[str, list[int]] = defaultdict(list)

    for index, pr in enumerate(prs):
        if not isinstance(pr, Mapping):
            errors.append(f"PULL_REQUEST_{index}_INVALID")
            continue
        number = pr.get("number")
        if isinstance(number, bool) or not isinstance(number, int) or number < 1:
            errors.append(f"PULL_REQUEST_{index}_NUMBER_INVALID")
            continue
        if pr.get("state") != "open":
            continue
        workstream = pr.get("workstream_key")
        if isinstance(workstream, str) and workstream.strip():
            workstreams[workstream].append(number)

        head_sha = pr.get("head_sha")
        if not _valid_sha(head_sha):
            errors.append(f"PR_{number}_HEAD_SHA_INVALID")
            continue
        runs = pr.get("workflow_runs", [])
        if not isinstance(runs, list):
            errors.append(f"PR_{number}_WORKFLOW_RUNS_INVALID")
            runs = []
        exact_runs = [
            run for run in runs
            if isinstance(run, Mapping) and run.get("head_sha") == head_sha
        ]
        non_green = [
            run for run in exact_runs
            if run.get("status") == "completed" and run.get("conclusion") != "success"
        ]
        # An explicitly present empty jobs list is materially different from
        # an omitted jobs field: the former means the workflow failed without
        # any job records being reported by the caller's GitHub snapshot.
        no_job_records = [
            run for run in non_green
            if run.get("conclusion") == "failure" and run.get("jobs") == []
        ]
        for run in no_job_records:
            findings.append({
                "priority": "P0",
                "category": "EXACT_HEAD_WORKFLOW_FAILED_NO_JOB_RECORDS",
                "target": f"PR #{number}",
                "evidence": (
                    f"{run.get('name', 'unnamed workflow')} failed on the exact PR head "
                    "but the supplied snapshot explicitly contains zero job records."
                ),
                "recommended_action": (
                    "Investigate workflow-level startup, dispatch, configuration, "
                    "permissions and GitHub Actions execution metadata before changing source code. "
                    "Do not classify this as a source-test failure without job-level evidence."
                ),
            })
        actionable_non_green = [run for run in non_green if run not in no_job_records]
        if actionable_non_green:
            names = sorted(
                f"{run.get('name', 'unnamed workflow')} ({run.get('conclusion')})"
                for run in actionable_non_green
            )
            category = (
                "EXACT_HEAD_CI_FAILURE"
                if any(run.get("conclusion") == "failure" for run in actionable_non_green)
                else "EXACT_HEAD_CI_NOT_GREEN"
            )
            findings.append({
                "priority": "P0",
                "category": category,
                "target": f"PR #{number}",
                "evidence": f"Non-green exact-head workflows: {', '.join(names)}",
                "recommended_action": "Resolve failed, cancelled, action-required or otherwise non-success checks; rerun CI on the new exact head.",
            })
        elif not exact_runs:
            findings.append({
                "priority": "P1",
                "category": "EXACT_HEAD_CI_MISSING",
                "target": f"PR #{number}",
                "evidence": "No workflow run in the supplied snapshot is bound to the current PR head SHA.",
                "recommended_action": "Trigger or repair workflow coverage and validate the exact current head before acceptance.",
            })
        elif any(run.get("status") != "completed" for run in exact_runs):
            findings.append({
                "priority": "P1",
                "category": "EXACT_HEAD_CI_PENDING",
                "target": f"PR #{number}",
                "evidence": "At least one exact-head workflow is still pending or in progress.",
                "recommended_action": "Wait for completion; do not treat pending checks as acceptance.",
            })

        # FI-012: when a workflow snapshot declares its required job names,
        # verify those jobs explicitly. Omitted declarations preserve legacy
        # workflow-level snapshots; declared requirements fail closed.
        for run in exact_runs:
            required_jobs = run.get("required_jobs")
            if required_jobs is None:
                continue
            if (
                not isinstance(required_jobs, list)
                or not required_jobs
                or any(not isinstance(name, str) or not name.strip() for name in required_jobs)
                or len(required_jobs) != len(set(required_jobs))
            ):
                findings.append({
                    "priority": "P0",
                    "category": "EXACT_HEAD_REQUIRED_JOB_CONTRACT_INVALID",
                    "target": f"PR #{number}",
                    "evidence": f"{run.get('name', 'unnamed workflow')} has an invalid required_jobs declaration.",
                    "recommended_action": "Correct the required job contract; do not infer coverage from malformed metadata.",
                })
                continue
            jobs = run.get("jobs")
            if not isinstance(jobs, list):
                findings.append({
                    "priority": "P0",
                    "category": "EXACT_HEAD_REQUIRED_JOB_EVIDENCE_MISSING",
                    "target": f"PR #{number}",
                    "evidence": f"{run.get('name', 'unnamed workflow')} declares required jobs but job records are absent.",
                    "recommended_action": "Retrieve complete Actions job metadata; keep acceptance UNVERIFIED until collected.",
                })
                continue
            observed = {
                job.get("name"): job
                for job in jobs
                if isinstance(job, Mapping) and isinstance(job.get("name"), str)
            }
            missing_jobs = sorted(set(required_jobs) - set(observed))
            skipped_jobs = sorted(
                name for name in required_jobs
                if name in observed and observed[name].get("conclusion") == "skipped"
            )
            failed_jobs = sorted(
                name for name in required_jobs
                if name in observed
                and observed[name].get("conclusion") not in {"success"}
                and name not in skipped_jobs
            )
            if missing_jobs or skipped_jobs or failed_jobs:
                details = []
                if missing_jobs:
                    details.append("missing=" + ", ".join(missing_jobs))
                if skipped_jobs:
                    details.append("skipped=" + ", ".join(skipped_jobs))
                if failed_jobs:
                    details.append("non-success=" + ", ".join(failed_jobs))
                findings.append({
                    "priority": "P0",
                    "category": "EXACT_HEAD_REQUIRED_JOB_NOT_SATISFIED",
                    "target": f"PR #{number}",
                    "evidence": f"{run.get('name', 'unnamed workflow')}: " + "; ".join(details),
                    "recommended_action": "Restore required job execution or explicitly revise the reviewed job contract; rerun on the exact head.",
                })

        if pr.get("mergeable") is False or pr.get("mergeable_state") == "dirty":
            findings.append({
                "priority": "P1",
                "category": "BRANCH_CONFLICT",
                "target": f"PR #{number}",
                "evidence": "GitHub reports the PR as non-mergeable or dirty.",
                "recommended_action": "Resolve the branch conflict on the intended dependency base and rerun all affected checks.",
            })

        base_branch = pr.get("base_branch")
        base_sha = pr.get("base_sha")
        current_base_sha = branch_heads.get(base_branch) if isinstance(base_branch, str) else None
        if _valid_sha(base_sha) and _valid_sha(current_base_sha) and base_sha != current_base_sha:
            findings.append({
                "priority": "P1",
                "category": "BASE_BRANCH_MOVED",
                "target": f"PR #{number}",
                "evidence": f"PR base was {base_sha}; observed {base_branch} head is {current_base_sha}.",
                "recommended_action": "Refresh the PR against the current intended base and rerun exact-head validation.",
            })

        changed_files = pr.get("changed_files")
        expected_max = pr.get("expected_changed_files_max")
        if (
            isinstance(changed_files, int) and not isinstance(changed_files, bool)
            and isinstance(expected_max, int) and not isinstance(expected_max, bool)
            and expected_max >= 0 and changed_files > expected_max
        ):
            findings.append({
                "priority": "P1",
                "category": "CHANGESET_SCOPE_EXCEEDED",
                "target": f"PR #{number}",
                "evidence": f"{changed_files} changed files exceed the declared maximum of {expected_max}.",
                "recommended_action": "Split unrelated history or changes into correctly based, reviewable PRs.",
            })

    for workstream, numbers in workstreams.items():
        if len(numbers) > 1:
            ordered = sorted(numbers)
            findings.append({
                "priority": "P1",
                "category": "DUPLICATE_WORKSTREAM_CANDIDATES",
                "target": workstream,
                "evidence": f"Multiple open PRs claim the same workstream: {', '.join(f'#{n}' for n in ordered)}.",
                "recommended_action": "Select one canonical candidate, mark alternatives superseded, and stop parallel edits to duplicate branches.",
            })

    for index, gap in enumerate(integrations):
        if not isinstance(gap, Mapping):
            errors.append(f"INTEGRATION_GAP_{index}_INVALID")
            continue
        if gap.get("integrated") is False:
            capability = gap.get("capability")
            source_branch = gap.get("source_branch")
            target_branch = gap.get("target_branch")
            findings.append({
                "priority": "P1",
                "category": "CAPABILITY_NOT_IN_TARGET_BRANCH",
                "target": str(capability or f"integration gap {index}"),
                "evidence": f"Recorded as merged into {source_branch}, but not integrated into {target_branch}.",
                "recommended_action": "Plan a dependency-aware integration PR into the target branch and validate the combined tree.",
            })

    findings.sort(
        key=lambda item: (
            PRIORITY_ORDER[item["priority"]],
            item["category"],
            item["target"],
        )
    )
    return {
        "schema": "imia.validation-failure-triage-report.v1",
        "repository": repository,
        "default_branch": default_branch,
        "default_branch_sha": default_sha,
        "finding_count": len(findings),
        "findings": findings,
        "snapshot_errors": sorted(set(errors)),
        "acceptance": "BLOCKED" if findings or errors else "NO_RECORDED_FAILURE_POINTS",
        "interpretation": {
            "ci_is_commit_scoped": True,
            "github_metadata_is_not_mathematical_proof": True,
            "software_test_success_is_not_empirical_replication": True,
            "triage_does_not_authenticate_evidence": True,
        },
    }
