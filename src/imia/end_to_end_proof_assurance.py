"""End-to-end read-only proof assurance handoff.

Connects integrated proof acceptance with external proof audit and emits a
case-by-case final-human-decision handoff. It never declares a theorem solved.
"""
from dataclasses import asdict, dataclass
import hashlib
import json
from typing import Iterable

from .integrated_proof_acceptance import (
    IntegratedAcceptanceReport, IntegratedAcceptanceRegistry,
    validate_integrated_acceptance_registry,
)
from .external_proof_audit import (
    ExternalProofAuditReport, validate_external_audit_report,
)

CASE_DECISIONS = frozenset({
    "READY_FOR_FINAL_HUMAN_DECISION", "BLOCKED", "REJECTED",
})
PORTFOLIO_DECISIONS = frozenset({
    "ALL_CASES_READY_FOR_FINAL_HUMAN_DECISION", "PORTFOLIO_REQUIRES_REVIEW",
})

def _canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, default=str, allow_nan=False).encode("utf-8")
def _digest(value): return hashlib.sha256(_canonical(value)).hexdigest()
def _required(value, name):
    if not isinstance(value, str) or not value.strip(): raise ValueError(name + " is required")

@dataclass(frozen=True)
class ProofAssuranceCase:
    case_id: str
    claim_id: str
    candidate_id: str
    integrated_decision: str
    external_audit_decision: str
    final_handoff_decision: str
    blockers: tuple[str, ...]
    findings: tuple[str, ...]
    evidence_digests: tuple[tuple[str, str], ...]
    assessment_sha256: str

@dataclass(frozen=True)
class ProofAssuranceReport:
    workflow_id: str
    integrated_acceptance_sha256: str
    external_audit_sha256: str
    cases: tuple[ProofAssuranceCase, ...]
    case_count: int
    ready_count: int
    blocked_count: int
    rejected_count: int
    decision: str
    report_sha256: str
    proof_validity: str = "NOT_VERIFIED"
    theorem_resolution: str = "NOT_ASSESSED"
    claim_state_mutated: bool = False

@dataclass(frozen=True)
class ProofAssuranceRegistry:
    reports: tuple[ProofAssuranceReport, ...] = ()

def _integrated_payload(report):
    return {
        "workflow_id": report.workflow_id,
        "assessments": [asdict(x) for x in report.assessments],
        "case_count": report.case_count, "eligible_count": report.eligible_count,
        "blocked_count": report.blocked_count, "rejected_count": report.rejected_count,
        "proof_validity": report.proof_validity,
        "claim_state_mutated": report.claim_state_mutated,
    }

def evaluate_proof_assurance_chain(
    integrated: IntegratedAcceptanceReport,
    external: ExternalProofAuditReport,
) -> ProofAssuranceReport:
    """Join exact integrated-acceptance and external-audit reports."""
    if not isinstance(integrated, IntegratedAcceptanceReport):
        raise ValueError("IntegratedAcceptanceReport required")
    if not isinstance(external, ExternalProofAuditReport):
        raise ValueError("ExternalProofAuditReport required")
    validate_integrated_acceptance_registry(IntegratedAcceptanceRegistry((integrated,)))
    validate_external_audit_report(external)
    if external.acceptance_report_sha256 != integrated.report_sha256:
        raise ValueError("external audit is not bound to this integrated acceptance report")
    upstream = {x.case_id: x for x in integrated.assessments}
    audited = {x.case_id: x for x in external.assessments}
    if len(upstream) != len(integrated.assessments) or len(audited) != len(external.assessments):
        raise ValueError("duplicate case identifiers in assurance inputs")
    if set(upstream) != set(audited):
        raise ValueError("external audit portfolio must cover exactly the integrated acceptance cases")
    rows = []
    for case_id in sorted(upstream):
        accepted = upstream[case_id]
        audit = audited[case_id]
        if (accepted.claim_id, accepted.candidate_id) != (audit.claim_id, audit.candidate_id):
            raise ValueError("external audit claim/candidate binding mismatch")
        blockers = list(accepted.blockers)
        blockers.extend(audit.blockers)
        if accepted.decision == "REJECTED" or audit.decision == "REJECTED":
            decision = "REJECTED"
        elif accepted.decision != "ELIGIBLE_FOR_EXTERNAL_FINAL_REVIEW":
            decision = "BLOCKED"
            blockers.append("integrated acceptance did not authorize external final review")
        elif audit.decision != "EXTERNAL_AUDIT_ACCEPTED_PENDING_FINAL_HUMAN_DECISION":
            decision = "BLOCKED"
            blockers.append("external audit did not accept the case for final human decision")
        else:
            decision = "READY_FOR_FINAL_HUMAN_DECISION"
        digests = tuple(sorted(
            tuple(accepted.evidence_digests) +
            (("integrated_acceptance_report_sha256", integrated.report_sha256),
             ("external_audit_report_sha256", external.report_sha256),
             ("external_audit_evidence_sha256", audit.audit_evidence_sha256))
        ))
        provisional = ProofAssuranceCase(
            case_id=case_id, claim_id=accepted.claim_id,
            candidate_id=accepted.candidate_id,
            integrated_decision=accepted.decision,
            external_audit_decision=audit.decision,
            final_handoff_decision=decision,
            blockers=tuple(sorted(set(blockers))),
            findings=tuple(audit.findings), evidence_digests=digests,
            assessment_sha256="",
        )
        rows.append(ProofAssuranceCase(**{
            **asdict(provisional),
            "assessment_sha256": _digest(asdict(provisional)),
        }))
    ready = sum(x.final_handoff_decision == "READY_FOR_FINAL_HUMAN_DECISION" for x in rows)
    rejected = sum(x.final_handoff_decision == "REJECTED" for x in rows)
    blocked = len(rows) - ready - rejected
    decision = "ALL_CASES_READY_FOR_FINAL_HUMAN_DECISION" if rows and ready == len(rows) else "PORTFOLIO_REQUIRES_REVIEW"
    payload = {
        "workflow_id": integrated.workflow_id,
        "integrated_acceptance_sha256": integrated.report_sha256,
        "external_audit_sha256": external.report_sha256,
        "cases": [asdict(x) for x in rows], "case_count": len(rows),
        "ready_count": ready, "blocked_count": blocked, "rejected_count": rejected,
        "decision": decision, "proof_validity": "NOT_VERIFIED",
        "theorem_resolution": "NOT_ASSESSED", "claim_state_mutated": False,
    }
    report = ProofAssuranceReport(
        integrated.workflow_id, integrated.report_sha256, external.report_sha256,
        tuple(rows), len(rows), ready, blocked, rejected, decision, _digest(payload),
    )
    validate_proof_assurance_report(report)
    return report

def validate_proof_assurance_report(report: ProofAssuranceReport) -> None:
    if not isinstance(report, ProofAssuranceReport):
        raise ValueError("ProofAssuranceReport required")
    _required(report.workflow_id, "workflow_id")
    if report.case_count != len(report.cases) or not report.cases:
        raise ValueError("assurance case count mismatch")
    if len({x.case_id for x in report.cases}) != len(report.cases):
        raise ValueError("duplicate assurance case")
    for item in report.cases:
        if item.final_handoff_decision not in CASE_DECISIONS:
            raise ValueError("unsupported case handoff decision")
        if _digest({**asdict(item), "assessment_sha256": ""}) != item.assessment_sha256:
            raise ValueError("assurance case digest mismatch")
        if not item.evidence_digests or any(
            not isinstance(k, str) or not k.strip() or
            not isinstance(v, str) or len(v) != 64 or
            any(c not in "0123456789abcdef" for c in v)
            for k, v in item.evidence_digests
        ):
            raise ValueError("assurance evidence digest manifest is invalid")
    ready = sum(x.final_handoff_decision == "READY_FOR_FINAL_HUMAN_DECISION" for x in report.cases)
    rejected = sum(x.final_handoff_decision == "REJECTED" for x in report.cases)
    blocked = report.case_count - ready - rejected
    expected = "ALL_CASES_READY_FOR_FINAL_HUMAN_DECISION" if ready == report.case_count else "PORTFOLIO_REQUIRES_REVIEW"
    if (report.ready_count, report.blocked_count, report.rejected_count) != (ready, blocked, rejected):
        raise ValueError("assurance aggregate counts mismatch")
    if report.decision != expected:
        raise ValueError("assurance portfolio decision mismatch")
    if (report.proof_validity, report.theorem_resolution, report.claim_state_mutated) != ("NOT_VERIFIED", "NOT_ASSESSED", False):
        raise ValueError("assurance handoff cannot promote theorem state")
    payload = {
        "workflow_id": report.workflow_id,
        "integrated_acceptance_sha256": report.integrated_acceptance_sha256,
        "external_audit_sha256": report.external_audit_sha256,
        "cases": [asdict(x) for x in report.cases], "case_count": report.case_count,
        "ready_count": ready, "blocked_count": blocked, "rejected_count": rejected,
        "decision": report.decision, "proof_validity": report.proof_validity,
        "theorem_resolution": report.theorem_resolution,
        "claim_state_mutated": report.claim_state_mutated,
    }
    if _digest(payload) != report.report_sha256:
        raise ValueError("assurance report digest mismatch")

def append_proof_assurance_report(
    registry: ProofAssuranceRegistry, report: ProofAssuranceReport,
) -> ProofAssuranceRegistry:
    if not isinstance(registry, ProofAssuranceRegistry):
        raise ValueError("ProofAssuranceRegistry required")
    for item in registry.reports: validate_proof_assurance_report(item)
    validate_proof_assurance_report(report)
    if report.workflow_id in {x.workflow_id for x in registry.reports}:
        raise ValueError("workflow_id already exists in append-only assurance registry")
    updated = ProofAssuranceRegistry(registry.reports + (report,))
    for item in updated.reports: validate_proof_assurance_report(item)
    return updated

def validate_proof_assurance_registry(registry: ProofAssuranceRegistry) -> None:
    if not isinstance(registry, ProofAssuranceRegistry):
        raise ValueError("ProofAssuranceRegistry required")
    ids = set()
    for report in registry.reports:
        validate_proof_assurance_report(report)
        if report.workflow_id in ids: raise ValueError("duplicate workflow_id")
        ids.add(report.workflow_id)
