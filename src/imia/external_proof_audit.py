"""External proof audit gate for candidates eligible for final human review.

This module validates exact bindings and caller-supplied external audit records.
It does not authenticate auditor identity, inspect proof artifacts, execute Lean,
or decide mathematical truth. A positive result means external audit acceptance
is recorded and ready for final human mathematical judgment only.
"""
from dataclasses import asdict, dataclass
import hashlib
import json
import re
from typing import Iterable

from .integrated_proof_acceptance import (
    IntegratedAcceptanceReport, validate_integrated_acceptance_registry,
)

AUDIT_DECISIONS = frozenset({"ACCEPT", "REQUEST_CHANGES", "INCONCLUSIVE", "REJECT"})
FINAL_DECISIONS = frozenset({
    "EXTERNAL_AUDIT_ACCEPTED_PENDING_FINAL_HUMAN_DECISION",
    "BLOCKED", "REJECTED",
})


def _canonical(value: object) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, default=str).encode("utf-8")


def _digest(value: object) -> str:
    return hashlib.sha256(_canonical(value)).hexdigest()


def _required(value: object, name: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(name + " is required")


def _sha(value: object, name: str) -> None:
    if not isinstance(value, str) or not re.fullmatch(r"[0-9a-f]{64}", value):
        raise ValueError(name + " must be a lowercase SHA-256 digest")


@dataclass(frozen=True)
class ExternalProofAudit:
    audit_id: str
    case_id: str
    claim_id: str
    candidate_id: str
    statement_id: str
    statement_version: int
    statement_sha256: str
    source_sha256: str
    acceptance_report_sha256: str
    auditor_id: str
    auditor_organization: str
    audit_scope: str
    decision: str
    findings: tuple[str, ...]
    audit_evidence_sha256: str
    auditor_attestation_sha256: str
    audit_sha256: str

    def payload(self) -> dict:
        return {k: v for k, v in asdict(self).items() if k != "audit_sha256"}

    def validate(self) -> None:
        for name in ("audit_id", "case_id", "claim_id", "candidate_id",
                     "statement_id", "auditor_id", "auditor_organization",
                     "audit_scope"):
            _required(getattr(self, name), name)
        if isinstance(self.statement_version, bool) or not isinstance(self.statement_version, int) or self.statement_version < 1:
            raise ValueError("statement_version must be a positive integer")
        for name in ("statement_sha256", "source_sha256",
                     "acceptance_report_sha256", "audit_evidence_sha256",
                     "auditor_attestation_sha256", "audit_sha256"):
            _sha(getattr(self, name), name)
        if self.decision not in AUDIT_DECISIONS:
            raise ValueError("unsupported external audit decision")
        if not isinstance(self.findings, tuple) or any(
            not isinstance(x, str) or not x.strip() for x in self.findings
        ):
            raise ValueError("findings must be a tuple of non-empty strings")
        if self.decision == "ACCEPT" and self.findings:
            raise ValueError("ACCEPT cannot contain unresolved findings")
        if self.decision in {"REQUEST_CHANGES", "INCONCLUSIVE", "REJECT"} and not self.findings:
            raise ValueError("non-accepting audit decisions require explicit findings")
        if self.audit_sha256 != _digest(self.payload()):
            raise ValueError("external audit record digest mismatch")


@dataclass(frozen=True)
class ExternalAuditCaseAssessment:
    case_id: str
    claim_id: str
    candidate_id: str
    decision: str
    audit_id: str
    blockers: tuple[str, ...]
    findings: tuple[str, ...]
    auditor_organization: str
    audit_evidence_sha256: str
    proof_validity: str = "NOT_VERIFIED"
    theorem_resolution: str = "NOT_ASSESSED"
    claim_state_mutated: bool = False
    assessment_sha256: str = ""


@dataclass(frozen=True)
class ExternalProofAuditReport:
    workflow_id: str
    acceptance_report_sha256: str
    assessments: tuple[ExternalAuditCaseAssessment, ...]
    case_count: int
    accepted_count: int
    blocked_count: int
    rejected_count: int
    report_sha256: str
    proof_validity: str = "NOT_VERIFIED"
    theorem_resolution: str = "NOT_ASSESSED"
    claim_state_mutated: bool = False


def create_external_proof_audit(
    *, audit_id: str, case_id: str, claim_id: str, candidate_id: str,
    statement_id: str, statement_version: int, statement_sha256: str,
    source_sha256: str, acceptance_report_sha256: str,
    auditor_id: str, auditor_organization: str, audit_scope: str,
    decision: str, findings: Iterable[str],
    audit_evidence_sha256: str, auditor_attestation_sha256: str,
) -> ExternalProofAudit:
    item = ExternalProofAudit(
        audit_id=audit_id, case_id=case_id, claim_id=claim_id,
        candidate_id=candidate_id, statement_id=statement_id,
        statement_version=statement_version, statement_sha256=statement_sha256,
        source_sha256=source_sha256,
        acceptance_report_sha256=acceptance_report_sha256,
        auditor_id=auditor_id, auditor_organization=auditor_organization,
        audit_scope=audit_scope, decision=decision, findings=tuple(findings),
        audit_evidence_sha256=audit_evidence_sha256,
        auditor_attestation_sha256=auditor_attestation_sha256,
        audit_sha256="",
    )
    result = ExternalProofAudit(**{
        **asdict(item), "audit_sha256": _digest(item.payload())
    })
    result.validate()
    return result


def _acceptance_payload(report: IntegratedAcceptanceReport) -> dict:
    return {
        "workflow_id": report.workflow_id,
        "assessments": [asdict(x) for x in report.assessments],
        "case_count": report.case_count, "eligible_count": report.eligible_count,
        "blocked_count": report.blocked_count, "rejected_count": report.rejected_count,
        "proof_validity": report.proof_validity,
        "claim_state_mutated": report.claim_state_mutated,
    }


def validate_external_audit_report(report: ExternalProofAuditReport) -> None:
    if not isinstance(report, ExternalProofAuditReport):
        raise ValueError("ExternalProofAuditReport required")
    _required(report.workflow_id, "workflow_id")
    _sha(report.acceptance_report_sha256, "acceptance_report_sha256")
    if report.case_count != len(report.assessments) or not report.assessments:
        raise ValueError("external audit case count mismatch")
    if (report.proof_validity != "NOT_VERIFIED" or
        report.theorem_resolution != "NOT_ASSESSED" or report.claim_state_mutated):
        raise ValueError("external audit cannot promote proof validity or mutate theorem claims")
    ids = set()
    for item in report.assessments:
        if item.case_id in ids:
            raise ValueError("duplicate external audit case")
        ids.add(item.case_id)
        if item.decision not in FINAL_DECISIONS:
            raise ValueError("unsupported final audit decision")
        if item.proof_validity != "NOT_VERIFIED" or item.theorem_resolution != "NOT_ASSESSED" or item.claim_state_mutated:
            raise ValueError("case assessment violates proof-state invariants")
        if _digest({**asdict(item), "assessment_sha256": ""}) != item.assessment_sha256:
            raise ValueError("external audit case assessment digest mismatch")
    accepted = sum(x.decision == "EXTERNAL_AUDIT_ACCEPTED_PENDING_FINAL_HUMAN_DECISION" for x in report.assessments)
    rejected = sum(x.decision == "REJECTED" for x in report.assessments)
    blocked = report.case_count - accepted - rejected
    if (report.accepted_count, report.blocked_count, report.rejected_count) != (accepted, blocked, rejected):
        raise ValueError("external audit decision counts mismatch")
    payload = {
        "workflow_id": report.workflow_id,
        "acceptance_report_sha256": report.acceptance_report_sha256,
        "assessments": [asdict(x) for x in report.assessments],
        "case_count": report.case_count, "accepted_count": accepted,
        "blocked_count": blocked, "rejected_count": rejected,
        "proof_validity": "NOT_VERIFIED", "theorem_resolution": "NOT_ASSESSED",
        "claim_state_mutated": False,
    }
    if _digest(payload) != report.report_sha256:
        raise ValueError("external proof audit report digest mismatch")


def assess_external_proof_audits(
    workflow_id: str, acceptance_report: IntegratedAcceptanceReport,
    audits: Iterable[ExternalProofAudit],
) -> ExternalProofAuditReport:
    """Assess external audits against the exact upstream acceptance report.

    Missing audit blocks. Upstream cases not eligible for external review remain
    blocked. Caller-supplied auditor identity/attestation are recorded, not
    authenticated by this module.
    """
    _required(workflow_id, "workflow_id")
    if not isinstance(acceptance_report, IntegratedAcceptanceReport):
        raise ValueError("IntegratedAcceptanceReport required")
    if acceptance_report.case_count != len(acceptance_report.assessments):
        raise ValueError("upstream acceptance case count mismatch")
    if (acceptance_report.proof_validity != "NOT_VERIFIED" or
        acceptance_report.claim_state_mutated):
        raise ValueError("upstream acceptance report violates proof-state invariants")
    if _digest(_acceptance_payload(acceptance_report)) != acceptance_report.report_sha256:
        raise ValueError("upstream acceptance report digest mismatch")
    upstream = {x.case_id: x for x in acceptance_report.assessments}
    if len(upstream) != len(acceptance_report.assessments):
        raise ValueError("duplicate upstream acceptance case IDs")
    for item in acceptance_report.assessments:
        if _digest({**asdict(item), "assessment_sha256": ""}) != item.assessment_sha256:
            raise ValueError("upstream acceptance assessment digest mismatch")
    records = tuple(audits)
    for item in records:
        if not isinstance(item, ExternalProofAudit):
            raise ValueError("audits must contain ExternalProofAudit")
        item.validate()
    if len({x.audit_id for x in records}) != len(records):
        raise ValueError("duplicate external audit IDs")
    if len({x.case_id for x in records}) != len(records):
        raise ValueError("at most one external audit record per case is allowed")
    by_case = {x.case_id: x for x in records}
    unknown = set(by_case) - set(upstream)
    if unknown:
        raise ValueError("external audit references an unknown acceptance case")

    rows = []
    for case_id, case in sorted(upstream.items()):
        audit = by_case.get(case_id)
        blockers, findings = [], ()
        auditor_org, audit_id, evidence = "", "", ""
        if case.decision != "ELIGIBLE_FOR_EXTERNAL_FINAL_REVIEW":
            blockers.append("upstream integrated acceptance did not authorize external final review")
            decision = "REJECTED" if case.decision == "REJECTED" else "BLOCKED"
        elif audit is None:
            blockers.append("external proof audit record is missing")
            decision = "BLOCKED"
        else:
            audit_id, auditor_org = audit.audit_id, audit.auditor_organization
            findings, evidence = audit.findings, audit.audit_evidence_sha256
            upstream_digests = dict(case.evidence_digests)
            exact = (
                audit.claim_id == case.claim_id
                and audit.candidate_id == case.candidate_id
                and audit.acceptance_report_sha256 == acceptance_report.report_sha256
                and upstream_digests.get("statement_sha256") == audit.statement_sha256
                and upstream_digests.get("source_sha256") == audit.source_sha256
            )
            if not exact:
                blockers.append("external audit is not bound to the exact claim, candidate, and acceptance report")
            if audit.decision == "REJECT":
                decision = "REJECTED"
                blockers.extend(findings)
            elif audit.decision != "ACCEPT":
                decision = "BLOCKED"
                blockers.extend(findings)
                blockers.append("external audit did not accept the submitted candidate")
            elif not exact:
                decision = "BLOCKED"
            else:
                decision = "EXTERNAL_AUDIT_ACCEPTED_PENDING_FINAL_HUMAN_DECISION"
        provisional = ExternalAuditCaseAssessment(
            case_id=case_id, claim_id=case.claim_id,
            candidate_id=case.candidate_id, decision=decision,
            audit_id=audit_id, blockers=tuple(sorted(set(blockers))),
            findings=tuple(findings), auditor_organization=auditor_org,
            audit_evidence_sha256=evidence,
        )
        rows.append(ExternalAuditCaseAssessment(**{
            **asdict(provisional), "assessment_sha256": _digest(asdict(provisional))
        }))
    count = len(rows)
    accepted = sum(x.decision == "EXTERNAL_AUDIT_ACCEPTED_PENDING_FINAL_HUMAN_DECISION" for x in rows)
    rejected = sum(x.decision == "REJECTED" for x in rows)
    blocked = count - accepted - rejected
    payload = {
        "workflow_id": workflow_id,
        "acceptance_report_sha256": acceptance_report.report_sha256,
        "assessments": [asdict(x) for x in rows],
        "case_count": count, "accepted_count": accepted,
        "blocked_count": blocked, "rejected_count": rejected,
        "proof_validity": "NOT_VERIFIED", "theorem_resolution": "NOT_ASSESSED",
        "claim_state_mutated": False,
    }
    report = ExternalProofAuditReport(
        workflow_id=workflow_id,
        acceptance_report_sha256=acceptance_report.report_sha256,
        assessments=tuple(rows), case_count=count, accepted_count=accepted,
        blocked_count=blocked, rejected_count=rejected,
        report_sha256=_digest(payload),
    )
    validate_external_audit_report(report)
    return report
