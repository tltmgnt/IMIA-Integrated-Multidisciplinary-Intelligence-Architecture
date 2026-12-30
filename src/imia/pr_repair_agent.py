"""Fail-closed controller for evidence-driven GitHub PR repair.

This module prepares bounded repair plans from exact-head CI evidence. It does
not call an LLM, edit files, push commits, or merge PRs; those capabilities are
explicit adapters that must be supplied by a separately authorized runner.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
import re
from typing import Any


@dataclass(frozen=True)
class RepairEvidence:
    repository: str
    pr_number: int
    pr_state: str
    pr_head_sha: str
    observed_head_sha: str
    workflow_run_id: int
    workflow_head_sha: str
    workflow_conclusion: str
    failed_job: str
    log_excerpt: str

    @classmethod
    def from_mapping(cls, value: dict[str, Any]) -> "RepairEvidence":
        return cls(**{key: value[key] for key in cls.__dataclass_fields__})


@dataclass(frozen=True)
class RepairAssessment:
    decision: str
    phase: str
    failure_class: str | None
    root_cause: str | None
    allowed_paths: tuple[str, ...]
    required_checks: tuple[str, ...]
    blockers: tuple[str, ...]

    def to_dict(self) -> dict[str, Any]:
        result = asdict(self)
        result["allowed_paths"] = list(self.allowed_paths)
        result["required_checks"] = list(self.required_checks)
        result["blockers"] = list(self.blockers)
        return result


def assess_repair(evidence: RepairEvidence) -> RepairAssessment:
    """Assess evidence freshness and emit a constrained, non-mutating plan."""
    blockers: list[str] = []
    if evidence.pr_state != "open":
        blockers.append("target PR is not open; merged or closed PRs are immutable")
    if not re.fullmatch(r"[0-9a-f]{40}", evidence.pr_head_sha):
        blockers.append("PR head SHA is missing or malformed")
    if evidence.observed_head_sha != evidence.pr_head_sha:
        blockers.append("observed PR head is stale")
    if evidence.workflow_head_sha != evidence.pr_head_sha:
        blockers.append("workflow evidence is not bound to the current PR head")
    if evidence.workflow_conclusion != "failure":
        blockers.append("workflow does not provide a completed failure to diagnose")
    if not evidence.log_excerpt.strip():
        blockers.append("failure log excerpt is missing")
    if blockers:
        return RepairAssessment(
            "BLOCK", "EVIDENCE_GATE", None, None, (), (), tuple(blockers)
        )

    log = evidence.log_excerpt.lower()
    if "expected regex: 'content-addressed'" in log and "actual message:" in log:
        failure_class = "ERROR_CONTRACT_MISMATCH"
        root_cause = (
            "The handler rejects malformed artifact references, but its diagnostic "
            "omits the required 'content-addressed' contract phrase."
        )
        allowed_paths = ("src/imia/cnf_event_handlers.py", "tests/test_cnf_event_handlers.py")
    elif "assertionerror" in log:
        failure_class = "ASSERTION_FAILURE"
        root_cause = "A test assertion failed; inspect the complete traceback before editing."
        allowed_paths = ()
    elif "modulenotfounderror" in log or "importerror" in log:
        failure_class = "IMPORT_OR_DEPENDENCY_FAILURE"
        root_cause = "A Python import or dependency resolution failed."
        allowed_paths = ()
    elif "syntaxerror" in log or "indentationerror" in log:
        failure_class = "SYNTAX_FAILURE"
        root_cause = "The interpreter rejected source syntax or indentation."
        allowed_paths = ()
    else:
        return RepairAssessment(
            "ESCALATE", "DIAGNOSIS", "UNKNOWN_FAILURE", None, (), (),
            ("No safe deterministic failure signature matched; human diagnosis required.",)
        )

    return RepairAssessment(
        "PATCH_PLAN", "BOUNDED_REPAIR", failure_class, root_cause,
        allowed_paths,
        (
            "targeted failing test",
            "complete relevant test module",
            "full repository test suite",
            "fresh workflow run bound to the resulting exact head SHA",
            "independent diff and security-boundary review",
        ),
        (),
    )
