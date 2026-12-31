"""Evidence-gated campaign orchestration for IMIA PRs #1191–#1201.

Read-only campaign decisions are deterministic. Model output is advisory and
cannot override exact-head evidence, authorization, review, or human merge gates.
"""
from __future__ import annotations

import hashlib
import json
import re
from dataclasses import asdict, dataclass
from typing import Any, Protocol

_SHA = re.compile(r"^[0-9a-f]{40}$")
_CAMPAIGN = tuple(range(1191, 1202))


@dataclass(frozen=True)
class PRTarget:
    number: int
    objective: str
    depends_on: tuple[int, ...] = ()
    superseded_by: int | None = None


TARGETS = (
    PRTarget(1191, "Evidence-driven PR repair controller and UEE crosswalk"),
    PRTarget(1192, "Host-governed execution and independent acceptance", (1191,)),
    PRTarget(1193, "Earlier root-signed IDVN policy", (1191,), 1199),
    PRTarget(1194, "Earlier model planner/sandbox draft", (1192,), 1195),
    PRTarget(1195, "Model planner and sandbox executor", (1192,)),
    PRTarget(1196, "Connected planner and isolated executor", (1195,)),
    PRTarget(1197, "Repository capability and novelty documentation", (1191,)),
    PRTarget(1198, "IMIA research application", (1191,)),
    PRTarget(1199, "IDVN signed policy mainline integration", (1191,)),
    PRTarget(1200, "Read-only exact-head PR evidence intake", (1191, 1199)),
    PRTarget(1201, "Durable journal and TECT repair orchestration", (1200,)),
)


@dataclass(frozen=True)
class CheckObservation:
    name: str
    head_sha: str
    status: str
    conclusion: str | None = None
    run_id: str | None = None
    job_id: str | None = None
    log_digest: str | None = None


@dataclass(frozen=True)
class PRObservation:
    repository: str
    number: int
    state: str
    head_sha: str
    base_sha: str
    merged_at: str | None = None
    merge_sha: str | None = None
    draft: bool = False
    checks: tuple[CheckObservation, ...] = ()
    required_checks: tuple[str, ...] = ()
    independent_review: str = "NOT_PROVIDED"
    model_recommendation: str | None = None


@dataclass(frozen=True)
class CampaignDecision:
    number: int
    decision: str
    phase: str
    reason_codes: tuple[str, ...]
    required_actions: tuple[str, ...]
    evidence_gaps: tuple[str, ...]
    accepted_claims: tuple[str, ...] = ()

    def to_dict(self) -> dict[str, Any]:
        result = asdict(self)
        for key in ("reason_codes", "required_actions", "evidence_gaps", "accepted_claims"):
            result[key] = list(result[key])
        return result


@dataclass(frozen=True)
class CampaignReport:
    repository: str
    campaign_id: str
    decisions: tuple[CampaignDecision, ...]
    blocked_count: int
    verified_merged_count: int
    report_sha256: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "repository": self.repository,
            "campaign_id": self.campaign_id,
            "decisions": [item.to_dict() for item in self.decisions],
            "blocked_count": self.blocked_count,
            "verified_merged_count": self.verified_merged_count,
            "report_sha256": self.report_sha256,
        }


class CampaignPolicyError(ValueError):
    """Raised when campaign observations violate identity or evidence policy."""


class CampaignObserver(Protocol):
    def observe(self, repository: str, pr_number: int) -> PRObservation:
        """Return a fresh read-only PR and exact-head CI snapshot."""
        ...


def _canonical(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
                      allow_nan=False).encode("utf-8")


def validate_observation(item: PRObservation, repository: str, number: int) -> None:
    if item.repository != repository or item.number != number:
        raise CampaignPolicyError("observation target identity mismatch")
    if item.state not in {"open", "closed"}:
        raise CampaignPolicyError("unknown pull request state")
    if (not isinstance(item.head_sha, str) or not _SHA.fullmatch(item.head_sha)
            or not isinstance(item.base_sha, str) or not _SHA.fullmatch(item.base_sha)):
        raise CampaignPolicyError("PR head/base SHA is malformed")
    if item.merged_at is not None and (item.state != "closed" or item.merge_sha is None):
        raise CampaignPolicyError("merged PR metadata is inconsistent")
    if item.merge_sha is not None and (not isinstance(item.merge_sha, str) or not _SHA.fullmatch(item.merge_sha)):
        raise CampaignPolicyError("merge commit SHA is malformed")
    seen: set[tuple[str, str, str | None, str | None]] = set()
    for check in item.checks:
        if (not isinstance(check.name, str) or not check.name
                or not isinstance(check.head_sha, str) or not _SHA.fullmatch(check.head_sha)):
            raise CampaignPolicyError("check name or head SHA is invalid")
        key = (check.name, check.head_sha, check.run_id, check.job_id)
        if key in seen:
            raise CampaignPolicyError("duplicate check observation")
        seen.add(key)
        if check.status not in {"queued", "in_progress", "completed"}:
            raise CampaignPolicyError("unknown check status")
        if check.status == "completed" and check.conclusion not in {
            "success", "failure", "cancelled", "timed_out", "action_required", "neutral", "skipped"
        }:
            raise CampaignPolicyError("completed check has missing or unknown conclusion")


def decide_pr(target: PRTarget, item: PRObservation) -> CampaignDecision:
    """Apply precedence-ordered fail-closed policy to one observed PR."""
    reasons: list[str] = []
    if item.merged_at is not None:
        relevant = [c for c in item.checks if c.head_sha == item.head_sha]
        if not item.required_checks:
            return CampaignDecision(target.number, "MERGED_EVIDENCE_GAP", "POST_MERGE_AUDIT",
                                    ("REQUIRED_CHECK_SET_UNAVAILABLE",),
                                    ("Retrieve branch-protection required checks from trusted repository policy.",),
                                    ("Required check set is not known; observed green checks are not completeness proof.",))
        present = {c.name for c in relevant}
        missing = sorted(set(item.required_checks) - present)
        if missing:
            return CampaignDecision(target.number, "MERGED_EVIDENCE_GAP", "POST_MERGE_AUDIT",
                                    ("REQUIRED_CHECKS_MISSING",),
                                    ("Collect missing required check evidence for the exact PR head.",),
                                    tuple(f"Missing required check: {name}" for name in missing))
        if not relevant:
            return CampaignDecision(target.number, "MERGED_EVIDENCE_GAP", "POST_MERGE_AUDIT",
                                    ("MERGE_EXISTS", "NO_EXACT_HEAD_CHECKS"),
                                    ("Collect exact PR-head checks and post-merge workflow evidence.",),
                                    ("Exact PR-head check evidence is absent.",))
        pending = [c.name for c in relevant if c.status != "completed"]
        failed = [c.name for c in relevant if c.status == "completed" and c.conclusion != "success"]
        if pending:
            return CampaignDecision(target.number, "MERGED_EVIDENCE_GAP", "POST_MERGE_AUDIT",
                                    ("CHECKS_PENDING",), ("Poll exact-head checks to completion.",),
                                    tuple(f"Pending: {name}" for name in pending))
        if failed:
            return CampaignDecision(target.number, "MERGED_EVIDENCE_GAP", "POST_MERGE_AUDIT",
                                    ("CHECKS_NOT_ALL_GREEN",),
                                    ("Inspect failed job logs; do not alter merged history.",),
                                    tuple(f"Non-success: {name}" for name in failed))
        if item.independent_review != "PASS":
            return CampaignDecision(target.number, "MERGED_REVIEW_GAP", "INDEPENDENT_REVIEW",
                                    ("EXACT_HEAD_CHECKS_PASS",),
                                    ("Obtain distinct independent review bound to exact patch and head.",),
                                    ("Independent review is not PASS.",))
        return CampaignDecision(target.number, "VERIFIED_MERGED", "TECT_SOFTWARE_ACCEPTANCE",
                                ("MERGE_EXISTS", "EXACT_HEAD_CHECKS_PASS", "REVIEW_PASS"), (),
                                (), ("software-repair checks",))

    if item.state == "closed":
        decision = "SUPERSEDED_CLOSED" if target.superseded_by else "CLOSED_UNMERGED"
        action = (f"Verify closure lineage to PR #{target.superseded_by}.",) if target.superseded_by else (
            "Record closure rationale; do not reopen automatically.",)
        return CampaignDecision(target.number, decision, "LINEAGE_AUDIT",
                                ("CLOSED_WITHOUT_MERGE",), action,
                                ("Closure rationale/lineage review required.",))

    if target.superseded_by is not None:
        return CampaignDecision(target.number, "SUPERSEDED_OPEN", "LINEAGE_AUDIT",
                                ("SUPERSEDED_BY_LATER_INCREMENT",),
                                (f"Human-confirm closure as superseded by PR #{target.superseded_by}; never merge stale alternative.",),
                                ("Supersession/closure is not yet confirmed.",))

    relevant = [c for c in item.checks if c.head_sha == item.head_sha]
    if not item.required_checks:
        return CampaignDecision(target.number, "WAIT_FOR_REQUIRED_CHECK_POLICY", "EVIDENCE_GATE",
                                ("REQUIRED_CHECK_SET_UNAVAILABLE",),
                                ("Load trusted branch-protection required checks before evaluating CI completeness.",),
                                ("Required check set is not known.",))
    present = {c.name for c in relevant}
    missing = sorted(set(item.required_checks) - present)
    if missing:
        return CampaignDecision(target.number, "WAIT_FOR_EXACT_HEAD_EVIDENCE", "EVIDENCE_GATE",
                                ("REQUIRED_CHECKS_MISSING",),
                                ("Collect every required check on the current head.",),
                                tuple(f"Missing required check: {name}" for name in missing))
    if any(c.head_sha != item.head_sha for c in item.checks):
        reasons.append("STALE_CHECKS_IGNORED")
    if not relevant:
        return CampaignDecision(target.number, "WAIT_FOR_EXACT_HEAD_EVIDENCE", "EVIDENCE_GATE",
                                tuple(reasons + ["NO_EXACT_HEAD_CHECKS"]),
                                ("Collect current PR-head check-runs, jobs, and failure logs.",),
                                ("No check evidence bound to current head.",))
    pending = [c.name for c in relevant if c.status != "completed"]
    failed = [c for c in relevant if c.status == "completed" and c.conclusion != "success"]
    if pending:
        return CampaignDecision(target.number, "WAIT_FOR_CI", "VALIDATION",
                                tuple(reasons + ["CHECKS_PENDING"]),
                                ("Poll pending checks; do not patch or merge while evidence is incomplete.",),
                                tuple(f"Pending: {name}" for name in pending))
    if failed:
        gaps = tuple([f"Failed: {c.name}" for c in failed] +
                     [f"Missing log digest: {c.name}" for c in failed if not c.log_digest])
        return CampaignDecision(target.number, "DIAGNOSE_FAILURES", "ROOT_CAUSE",
                                tuple(reasons + ["EXACT_HEAD_FAILURES"]),
                                ("Fetch each failed job log; diagnose; propose bounded patch; rerun checks.",),
                                gaps)
    if item.independent_review != "PASS":
        return CampaignDecision(target.number, "READY_FOR_INDEPENDENT_REVIEW", "TECT_REVIEW",
                                tuple(reasons + ["ALL_EXACT_HEAD_CHECKS_PASS"]),
                                ("Obtain distinct independent review of exact diff and evidence.",),
                                ("Independent review is not PASS.",))
    return CampaignDecision(target.number, "READY_FOR_HUMAN_MERGE", "HUMAN_GATE",
                            tuple(reasons + ["CI_AND_REVIEW_PASS"]),
                            ("Human-authorized merge only; re-fetch and compare head immediately before merge.",), ())

@dataclass(frozen=True)
class FailureDiagnosis:
    failure_class: str
    decision: str
    matched_rule: str
    root_cause: str | None
    next_action: str


_FAILURE_RULES = (
    ("TIMEOUT", re.compile(r"timed out|timeout|deadline exceeded", re.IGNORECASE),
     "Execution exceeded a declared time bound.", "Inspect timeout budget and the last completed step; retry only if transient."),
    ("RESOURCE_EXHAUSTION", re.compile(r"out of memory|oom-kill|killed process|resource temporarily unavailable", re.IGNORECASE),
     "The runner reports resource exhaustion.", "Inspect memory/CPU/process limits and runner telemetry before changing source."),
    ("LINT", re.compile(r"ruff check|flake8|pylint|Found [0-9]+ errors|F[0-9]{3}|E[0-9]{3}", re.IGNORECASE),
     "A static-analysis command reported a violation.", "Use the exact diagnostic and file/line to prepare a minimal lint repair."),
    ("DEPENDENCY", re.compile(r"ModuleNotFoundError|ImportError|No matching distribution found|Could not find a version that satisfies", re.IGNORECASE),
     "Python import or dependency resolution failed.", "Check declared dependencies, supported versions, and install logs."),
    ("SYNTAX", re.compile(r"SyntaxError|IndentationError|invalid syntax", re.IGNORECASE),
     "The interpreter rejected source syntax or indentation.", "Inspect the first traceback location and surrounding diff."),
    ("TEST_ASSERTION", re.compile(r"AssertionError|FAILED .*::|assert .* failed", re.IGNORECASE),
     "A test assertion failed.", "Reproduce the smallest failing test and compare expected contract with implementation."),
    ("PERMISSION", re.compile(r"Permission denied|EACCES|403 Forbidden|Resource not accessible by integration", re.IGNORECASE),
     "The runner or token lacks required access.", "Inspect least-privilege workflow permissions and repository policy; do not broaden access blindly."),
    ("EXTERNAL_INFRASTRUCTURE", re.compile(r"Temporary failure in name resolution|Connection reset|502 Bad Gateway|503 Service Unavailable|504 Gateway Timeout|Could not resolve host", re.IGNORECASE),
     "An external service or network dependency failed.", "Inspect provider/runner status; retry only after classifying the event as transient."),
)


def diagnose_failure(log_text: str) -> FailureDiagnosis:
    """Classify a supplied log by first matching deterministic signature; unknowns escalate."""
    if not isinstance(log_text, str) or not log_text.strip():
        return FailureDiagnosis("MISSING_LOG", "BLOCK", "EMPTY_LOG", None,
                                "Fetch the complete failed-job log before diagnosing.")
    for failure_class, pattern, root_cause, next_action in _FAILURE_RULES:
        match = pattern.search(log_text)
        if match:
            return FailureDiagnosis(failure_class, "DIAGNOSE", match.group(0),
                                    root_cause, next_action)
    return FailureDiagnosis("UNKNOWN", "ESCALATE", "NO_KNOWN_SIGNATURE", None,
                            "Preserve the log and request human root-cause review; do not guess.")


class PRRepairCampaignAgent:
    """Read-only campaign agent with deterministic decisions and hash-bound report."""

    def __init__(self, repository: str, observer: CampaignObserver):
        if not isinstance(repository, str) or not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", repository):
            raise CampaignPolicyError("repository must be owner/name")
        self.repository = repository
        self.observer = observer

    def run(self, numbers: tuple[int, ...] = _CAMPAIGN) -> CampaignReport:
        if tuple(numbers) != _CAMPAIGN:
            raise CampaignPolicyError("campaign scope must be exactly PRs #1191 through #1201 in order")
        decisions: list[CampaignDecision] = []
        for target in TARGETS:
            observation = self.observer.observe(self.repository, target.number)
            validate_observation(observation, self.repository, target.number)
            decisions.append(decide_pr(target, observation))
        verified = sum(item.decision == "VERIFIED_MERGED" for item in decisions)
        blocked_states = {"BLOCK", "DIAGNOSE_FAILURES", "WAIT_FOR_CI",
                          "WAIT_FOR_EXACT_HEAD_EVIDENCE", "WAIT_FOR_REQUIRED_CHECK_POLICY", "MERGED_EVIDENCE_GAP",
                          "MERGED_REVIEW_GAP", "SUPERSEDED_OPEN"}
        blocked = sum(item.decision in blocked_states for item in decisions)
        body = {"repository": self.repository, "campaign_id": "IMIA-PR-1191-1201",
                "decisions": [item.to_dict() for item in decisions],
                "blocked_count": blocked, "verified_merged_count": verified}
        digest = hashlib.sha256(_canonical(body)).hexdigest()
        return CampaignReport(self.repository, body["campaign_id"], tuple(decisions),
                              blocked, verified, digest)
