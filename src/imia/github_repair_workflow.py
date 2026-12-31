"""GitHub-observed, append-only PR repair workflow controller.

The controller mirrors a conversational engineering loop: observe, diagnose,
propose next action, communicate evidence, and revalidate. GitHub I/O is an
injected host adapter; this module never owns credentials, creates commits,
pushes, approves, merges, or promotes scientific claims.
"""
from __future__ import annotations

import hashlib
import re
from collections.abc import Mapping, Sequence
from dataclasses import asdict, dataclass
from typing import Any, Protocol

from .research_event_store import ZERO_DIGEST, ResearchEventStore, event_digest
from .ueee_ci_governance_events import record_ci_governance_event

_SHA = re.compile(r"^[0-9a-f]{40}$")


class GitHubWorkflowError(RuntimeError):
    """Raised when a GitHub observation or workflow transition is unsafe."""


@dataclass(frozen=True)
class PullRequestSnapshot:
    repository: str
    number: int
    state: str
    base_sha: str
    head_sha: str
    head_ref: str
    mergeable: bool | None


@dataclass(frozen=True)
class CheckSnapshot:
    name: str
    status: str
    conclusion: str | None
    head_sha: str
    run_id: str
    job_id: str | None = None
    log_artifact_id: str | None = None
    diagnostic: str | None = None
    timeout_seconds: float | None = None


class GitHubRepairPort(Protocol):
    """Host-owned GitHub API boundary. Implementations must enforce least privilege."""

    def get_pull_request(self, repository: str, number: int) -> PullRequestSnapshot: ...

    def get_check_runs(self, repository: str, head_sha: str) -> Sequence[CheckSnapshot]: ...

    def get_job_log(self, repository: str, job_id: str) -> str: ...

    def upsert_pull_request_comment(
        self, repository: str, number: int, marker: str, body: str
    ) -> str: ...


@dataclass(frozen=True)
class WorkflowPolicy:
    required_checks: tuple[str, ...]
    allow_status_comments: bool = False
    require_mergeable: bool = True

    def validate(self) -> None:
        if not isinstance(self.allow_status_comments, bool):
            raise GitHubWorkflowError("allow_status_comments must be explicitly boolean")
        if not isinstance(self.require_mergeable, bool):
            raise GitHubWorkflowError("require_mergeable must be explicitly boolean")
        if not self.required_checks or len(set(self.required_checks)) != len(self.required_checks):
            raise GitHubWorkflowError("required checks must be non-empty and unique")
        if any(not isinstance(item, str) or not item.strip() for item in self.required_checks):
            raise GitHubWorkflowError("required check names must be non-empty strings")


@dataclass(frozen=True)
class WorkflowReport:
    status: str
    repository: str
    pr_number: int
    observed_head_sha: str
    required_checks: tuple[str, ...]
    check_counts: Mapping[str, int]
    next_action: str
    blockers: tuple[str, ...]
    comment_id: str | None
    event_count: int

    def to_dict(self) -> dict[str, Any]:
        result = asdict(self)
        result["required_checks"] = list(self.required_checks)
        result["blockers"] = list(self.blockers)
        result["check_counts"] = dict(self.check_counts)
        return result


def _append_audit(
    store: ResearchEventStore, session_id: str, event_type: str, payload: dict[str, Any]
) -> None:
    """Append one idempotent audit receipt; conflicting retries fail closed."""
    history = store.read_events(session_id)
    key = hashlib.sha256(
        f"{event_type}:{payload['workflow_id']}:{payload['phase']}".encode()
    ).hexdigest()
    payload = {**payload, "idempotency_key": key}
    matches = [
        event for event in history
        if event.get("event_type") == event_type
        and event.get("payload", {}).get("idempotency_key") == key
    ]
    if matches:
        if matches[0]["payload"] != payload:
            raise GitHubWorkflowError("idempotency key reused with conflicting workflow evidence")
        return
    event = {
        "sequence": len(history),
        "event_type": event_type,
        "payload": payload,
        "previous_digest": history[-1]["event_digest"] if history else ZERO_DIGEST,
    }
    event["event_digest"] = event_digest(event)
    store.append_event(session_id, event)


def _validate_snapshot(snapshot: PullRequestSnapshot, repository: str, number: int) -> None:
    if snapshot.repository != repository or snapshot.number != number:
        raise GitHubWorkflowError("GitHub adapter returned a different PR identity")
    if snapshot.state != "open":
        raise GitHubWorkflowError("repair workflow requires an open pull request")
    if not _SHA.fullmatch(snapshot.base_sha) or not _SHA.fullmatch(snapshot.head_sha):
        raise GitHubWorkflowError("GitHub adapter returned malformed base/head SHA")
    if not snapshot.head_ref:
        raise GitHubWorkflowError("PR head branch identity is missing")


def run_github_repair_observation(
    *,
    github: GitHubRepairPort,
    event_store: ResearchEventStore,
    session_id: str,
    repository: str,
    pr_number: int,
    workflow_id: str,
    policy: WorkflowPolicy,
) -> WorkflowReport:
    """Observe one PR head, classify its required CI evidence, and communicate status.

    This is the GitHub-facing observe/diagnose/communicate stage. It intentionally
    does not patch, commit, push, approve, merge, or change branch protection.
    """
    policy.validate()
    if not isinstance(workflow_id, str) or not workflow_id.strip():
        raise GitHubWorkflowError("workflow_id is required")
    if not isinstance(session_id, str) or not session_id.strip():
        raise GitHubWorkflowError("session_id is required")

    before = len(event_store.read_events(session_id))
    pr = github.get_pull_request(repository, pr_number)
    _validate_snapshot(pr, repository, pr_number)
    if policy.require_mergeable and pr.mergeable is not True:
        raise GitHubWorkflowError("PR mergeability is false or unknown; reconcile branch state before repair")

    checks = tuple(github.get_check_runs(repository, pr.head_sha))
    blockers: list[str] = []
    counts = {"success": 0, "failure": 0, "queued": 0, "cancelled": 0,
              "timed_out": 0, "skipped": 0, "other": 0}
    observed_names: set[str] = set()
    context = {
        "experiment_id": f"github-pr-{pr_number}",
        "source_component": "github-actions",
        "source_commit": pr.head_sha,
    }

    for check in checks:
        if not check.name or not check.run_id or not _SHA.fullmatch(check.head_sha):
            raise GitHubWorkflowError("check run is missing identity or exact commit binding")
        observed_names.add(check.name)
        observation_id = f"{workflow_id}:{check.run_id}:{check.name}"
        common = {
            "observation_id": observation_id,
            "workflow": check.name,
            "run_id": check.run_id,
            "observed_commit": check.head_sha,
        }
        if check.head_sha != pr.head_sha:
            record_ci_governance_event(
                event_id="E104", context=context, observation=common,
                event_store=event_store, session_id=session_id,
            )
            blockers.append(f"{check.name}: stale evidence for {check.head_sha}")
            counts["other"] += 1
            continue

        if check.status == "queued":
            event_id, extra, bucket = "E099", {"status": "queued"}, "queued"
        elif check.status == "completed" and check.conclusion == "success":
            event_id, extra, bucket = "E097", {
                "conclusion": "success", "check_name": check.name,
            }, "success"
        elif check.status == "completed" and check.conclusion == "failure":
            log = check.diagnostic or ""
            if check.job_id:
                log = github.get_job_log(repository, check.job_id) or log
            artifact_id = check.log_artifact_id or (
                f"github-actions-job:{check.job_id}" if check.job_id else ""
            )
            if not artifact_id or not log.strip():
                blockers.append(f"{check.name}: failed check lacks retained log identity/diagnostic")
                counts["failure"] += 1
                continue
            event_id, extra, bucket = "E098", {
                "conclusion": "failure", "check_name": check.name,
                "log_artifact_id": artifact_id,
                "diagnostic": log[:12000],
            }, "failure"
            blockers.append(f"{check.name}: failed; diagnose retained job log")
        elif check.status == "completed" and check.conclusion == "cancelled":
            event_id, extra, bucket = "E100", {
                "status": "cancelled", "cancellation_reason": check.diagnostic or "NOT_PROVIDED_BY_GITHUB",
            }, "cancelled"
            blockers.append(f"{check.name}: cancelled")
        elif check.status == "completed" and check.conclusion == "timed_out":
            if (
                isinstance(check.timeout_seconds, bool)
                or not isinstance(check.timeout_seconds, (int, float))
                or check.timeout_seconds <= 0
            ):
                blockers.append(f"{check.name}: timeout duration is unavailable; E101 not recorded")
                counts["timed_out"] += 1
                continue
            event_id, extra, bucket = "E101", {
                "status": "timed_out", "timeout_seconds": check.timeout_seconds,
            }, "timed_out"
            blockers.append(f"{check.name}: timed out")
        elif check.status == "completed" and check.conclusion == "skipped":
            event_id, extra, bucket = "E102", {
                "status": "skipped", "skip_reason": check.diagnostic or "NOT_PROVIDED_BY_GITHUB",
                "skip_permitted": False,
            }, "skipped"
            blockers.append(f"{check.name}: skipped; permission review required")
        else:
            counts["other"] += 1
            blockers.append(f"{check.name}: non-terminal or unclassified status")
            continue

        record_ci_governance_event(
            event_id=event_id, context=context, observation={**common, **extra},
            event_store=event_store, session_id=session_id,
        )
        counts[bucket] += 1

    missing = sorted(set(policy.required_checks) - observed_names)
    if missing:
        record_ci_governance_event(
            event_id="E103", context=context,
            observation={
                "observation_id": f"{workflow_id}:missing-required-checks",
                "workflow": "required-check-inventory", "run_id": workflow_id,
                "observed_commit": pr.head_sha,
                "required_checks": list(policy.required_checks),
                "observed_checks": sorted(observed_names),
            },
            event_store=event_store, session_id=session_id,
        )
        blockers.append("missing required checks: " + ", ".join(missing))

    # Re-read before communication. If the head moved, do not report stale evidence as current.
    after = github.get_pull_request(repository, pr_number)
    _validate_snapshot(after, repository, pr_number)
    if after.head_sha != pr.head_sha:
        record_ci_governance_event(
            event_id="E105", context=context,
            observation={
                "observation_id": f"{workflow_id}:head-changed-during-observation",
                "workflow": "pull-request-head", "run_id": workflow_id,
                "observed_commit": pr.head_sha,
                "successful_ci_commit": pr.head_sha,
                "current_commit": after.head_sha,
            },
            event_store=event_store, session_id=session_id,
        )
        blockers.append(f"PR head changed during observation: {pr.head_sha} -> {after.head_sha}")

    status = "BLOCKED" if blockers or counts["queued"] else "READY_FOR_REPAIR_REVIEW"
    next_action = (
        "RETRIEVE_LOGS_AND_DIAGNOSE" if counts["failure"] else
        "WAIT_FOR_REQUIRED_CHECKS" if counts["queued"] or missing else
        "INDEPENDENT_REVIEW_REQUIRED"
    )
    comment_id = None
    if policy.allow_status_comments:
        marker = f"<!-- imia-repair-workflow:{workflow_id} -->"
        body = (
            f"{marker}\n## IMIA PR repair observation\n"
            f"- PR: #{pr_number}\n- Observed head: `{pr.head_sha}`\n"
            f"- Required checks: {len(policy.required_checks)}\n"
            f"- Check outcomes: {counts}\n- Status: **{status}**\n"
            f"- Next action: `{next_action}`\n"
            + ("\n".join(f"- Blocker: {item}" for item in blockers) if blockers else
               "- No observation blockers; independent review remains required.")
            + "\n\nCI is repository-governance evidence only; it does not establish scientific truth, "
              "mathematical proof, TECT-X acceptance, or merge authorization."
        )
        comment_id = github.upsert_pull_request_comment(repository, pr_number, marker, body)

    _append_audit(event_store, session_id, "GITHUB_REPAIR_WORKFLOW_OBSERVED", {
        "workflow_id": workflow_id,
        "phase": "OBSERVE_AND_DIAGNOSE",
        "repository": repository,
        "pr_number": pr_number,
        "base_sha": pr.base_sha,
        "head_sha": pr.head_sha,
        "check_counts": counts,
        "required_checks": list(policy.required_checks),
        "missing_checks": missing,
        "blockers": blockers,
        "next_action": next_action,
        "comment_id": comment_id,
    })
    final_count = len(event_store.read_events(session_id))
    return WorkflowReport(
        status, repository, pr_number, pr.head_sha, policy.required_checks,
        counts, next_action, tuple(blockers), comment_id, final_count - before,
    )
