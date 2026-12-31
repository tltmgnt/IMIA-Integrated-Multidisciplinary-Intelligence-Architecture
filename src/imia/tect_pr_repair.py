# ruff: noqa: I001
"""Evidence-gated orchestration for independent TECT PR-repair agents.

This runtime coordinates supplied agent adapters; it does not provide an LLM,
credentials, sandbox, or GitHub write access. Adapters must be independently
configured and must return source-bound evidence. The runtime never approves,
merges, or declares scientific truth.
"""
from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Callable, Mapping
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import asdict, dataclass
from typing import Protocol


REQUIRED_ROLES = (
    "repository_reconnaissance",
    "ci_triage",
    "root_cause",
    "patch_review",
    "test_design",
    "adversarial_auditor",
    "evidence_controller",
)
VALID_STATUSES = frozenset({"PASS", "FAIL", "BLOCKED"})


@dataclass(frozen=True)
class RepairTask:
    repository: str
    pull_request: int
    base_sha: str
    head_sha: str
    objective: str


@dataclass(frozen=True)
class AgentReport:
    role: str
    status: str
    source_sha: str
    summary: str
    evidence_refs: tuple[str, ...] = ()
    findings: tuple[str, ...] = ()


class RepairAgent(Protocol):
    def review(self, task: RepairTask) -> AgentReport:
        """Return a structured report bound to task.head_sha."""
        ...


@dataclass(frozen=True)
class RepairDossier:
    repository: str
    pull_request: int
    base_sha: str
    head_sha: str
    disposition: str
    reports: tuple[AgentReport, ...]
    missing_roles: tuple[str, ...]
    errors: tuple[str, ...]
    dossier_sha256: str

    def to_dict(self) -> dict:
        return {
            "repository": self.repository,
            "pull_request": self.pull_request,
            "base_sha": self.base_sha,
            "head_sha": self.head_sha,
            "disposition": self.disposition,
            "reports": [asdict(report) for report in self.reports],
            "missing_roles": list(self.missing_roles),
            "errors": list(self.errors),
            "dossier_sha256": self.dossier_sha256,
        }

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), sort_keys=True, separators=(",", ":"))


def _valid_sha(value: str) -> bool:
    return isinstance(value, str) and re.fullmatch(r"[0-9a-fA-F]{40,64}", value) is not None


def _canonical_dossier(data: dict) -> bytes:
    # Hash excludes its own digest to avoid a recursive definition.
    body = {key: value for key, value in data.items() if key != "dossier_sha256"}
    return json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


class TECTRepairOrchestrator:
    """Run independent, read-only agent reviews and produce a fail-closed dossier.

    Agents are invoked concurrently. Their adapters are responsible for
    read-only isolation; this coordinator never passes credentials or write
    capabilities. A PASS means the adapter's assigned review completed, not
    that its claims are independently proven or accepted.
    """

    def __init__(self, agents: Mapping[str, RepairAgent | Callable[[RepairTask], AgentReport]],
                 max_workers: int = 7):
        if not isinstance(agents, Mapping):
            raise TypeError("agents must be a role-to-adapter mapping")
        if type(max_workers) is not int or not 1 <= max_workers <= 7:
            raise ValueError("max_workers must be an integer from 1 through 7")
        self._agents = dict(agents)
        self._max_workers = max_workers

    @staticmethod
    def _invoke(role: str, agent, task: RepairTask) -> AgentReport:
        review = getattr(agent, "review", None)
        if not callable(review):
            review = agent if callable(agent) else None
        if review is None:
            raise TypeError("agent must implement review(task)")
        report = review(task)
        if not isinstance(report, AgentReport):
            raise TypeError("agent must return AgentReport")
        if report.role != role:
            raise ValueError("agent report role mismatch")
        if report.status not in VALID_STATUSES:
            raise ValueError("invalid agent report status")
        if report.source_sha != task.head_sha:
            raise ValueError("agent report source SHA mismatch")
        if not isinstance(report.summary, str) or not report.summary.strip():
            raise ValueError("agent report summary is required")
        if any(not isinstance(ref, str) or not ref.strip() for ref in report.evidence_refs):
            raise ValueError("invalid evidence reference")
        if any(not isinstance(item, str) or not item.strip() for item in report.findings):
            raise ValueError("invalid finding")
        return report

    def run(self, task: RepairTask) -> RepairDossier:
        if not isinstance(task, RepairTask):
            raise TypeError("task must be RepairTask")
        if not isinstance(task.repository, str) or "/" not in task.repository:
            raise ValueError("repository must be owner/name")
        if type(task.pull_request) is not int or task.pull_request <= 0:
            raise ValueError("pull_request must be a positive integer")
        if not _valid_sha(task.base_sha) or not _valid_sha(task.head_sha):
            raise ValueError("base_sha and head_sha must be full hexadecimal commit SHAs")
        if not isinstance(task.objective, str) or not task.objective.strip():
            raise ValueError("objective is required")

        reports = []
        errors = []
        missing = tuple(role for role in REQUIRED_ROLES if role not in self._agents)
        unexpected = sorted(set(self._agents) - set(REQUIRED_ROLES))
        if unexpected:
            errors.append("unexpected agent roles: " + ",".join(unexpected))

        selected = [(role, self._agents[role]) for role in REQUIRED_ROLES if role in self._agents]
        with ThreadPoolExecutor(max_workers=min(self._max_workers, max(1, len(selected)))) as pool:
            futures = {pool.submit(self._invoke, role, agent, task): role
                       for role, agent in selected}
            for future in as_completed(futures):
                role = futures[future]
                try:
                    reports.append(future.result())
                except Exception as exc:  # noqa: BLE001 - isolate and record each adapter failure
                    errors.append(f"{role}: {type(exc).__name__}")
                    missing += (role,)

        reports.sort(key=lambda report: REQUIRED_ROLES.index(report.role))
        complete = not missing and not errors and len(reports) == len(REQUIRED_ROLES)
        all_pass = complete and all(report.status == "PASS" for report in reports)
        evidence_complete = all(report.evidence_refs for report in reports)
        disposition = (
            "READY_FOR_INDEPENDENT_REVIEW"
            if all_pass and evidence_complete
            else "REJECT" if any(report.status == "FAIL" for report in reports)
            else "BLOCKED"
        )
        if all_pass and not evidence_complete:
            errors.append("one or more PASS reports lack evidence references")
            disposition = "BLOCKED"

        # Normalize once, before hashing, so the digest covers the exact
        # representation returned to callers (including failure duplicates).
        normalized_missing = tuple(sorted(set(missing)))
        normalized_errors = tuple(sorted(set(errors)))
        base = {
            "repository": task.repository,
            "pull_request": task.pull_request,
            "base_sha": task.base_sha,
            "head_sha": task.head_sha,
            "disposition": disposition,
            "reports": [asdict(report) for report in reports],
            "missing_roles": list(normalized_missing),
            "errors": list(normalized_errors),
        }
        digest = hashlib.sha256(_canonical_dossier(base)).hexdigest()
        return RepairDossier(
            task.repository, task.pull_request, task.base_sha, task.head_sha,
            disposition, tuple(reports), normalized_missing,
            normalized_errors, digest,
        )
