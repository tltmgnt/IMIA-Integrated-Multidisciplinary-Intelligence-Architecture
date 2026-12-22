"""Independent structural audit of six Millennium research dossiers (Milestone 199).

Recomputes dossier and portfolio digests, checks canonical coverage and count
reconciliation, and verifies conservative proof-state invariants. This audit
does not inspect original proof artifacts, authenticate people, establish
independent organizations, or prove any Millennium Problem.
"""
from dataclasses import asdict, dataclass
import hashlib
import json
import re

from .end_to_end_millennium_validation import OPEN_PROBLEM_IDS
from .six_problem_final_certification_198 import (
    ProblemCertificationDossier,
    SixProblemCertificationReport,
    validate_six_problem_final_certification_report,
)

_SHA = re.compile(r"^[0-9a-f]{64}$")
_EXTERNAL_BLOCKER = "EXTERNAL_REVIEWER_IDENTITY_AND_PACKAGE_ARTIFACT_EQUIVALENCE_REQUIRE_EXTERNAL_AUDIT"


def _canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False, default=str).encode("utf-8")


def _digest(value):
    return hashlib.sha256(_canonical(value)).hexdigest()


def _sha(value, name):
    if not isinstance(value, str) or not _SHA.fullmatch(value):
        raise ValueError(name + " must be lowercase SHA-256")


def _dossier_payload(item):
    return {
        "problem_id": item.problem_id,
        "portfolio_decision": item.portfolio_decision,
        "package_decision": item.package_decision,
        "replay_decision": item.replay_decision,
        "package_sha256": item.package_sha256,
        "replay_report_sha256": item.replay_report_sha256,
        "reviewer_count": item.reviewer_count,
        "organization_count": item.organization_count,
        "replay_count": item.replay_count,
        "runner_count": item.runner_count,
        "environment_count": item.environment_count,
        "authenticated_replay_count": item.authenticated_replay_count,
        "successful_replay_count": item.successful_replay_count,
        "blockers": item.blockers,
        "dossier_decision": item.dossier_decision,
    }


def _report_payload(report):
    return {
        "portfolio_id": report.portfolio_id,
        "final_portfolio_sha256": report.final_portfolio_sha256,
        "external_acceptance_sha256": report.external_acceptance_sha256,
        "problem_dossiers": [asdict(x) for x in report.problem_dossiers],
        "expected_problem_ids": report.expected_problem_ids,
        "covered_problem_ids": report.covered_problem_ids,
        "missing_problem_ids": report.missing_problem_ids,
        "complete_dossier_count": report.complete_dossier_count,
        "blocked_dossier_count": report.blocked_dossier_count,
        "decision": report.decision,
        "proof_validity": report.proof_validity,
        "theorem_resolution": report.theorem_resolution,
        "claim_state_mutated": report.claim_state_mutated,
    }


@dataclass(frozen=True)
class DossierAuditFinding:
    problem_id: str
    integrity: str
    dossier_sha256: str
    recomputed_sha256: str
    inherited_blockers: tuple[str, ...]
    audit_findings: tuple[str, ...]
    disposition: str


@dataclass(frozen=True)
class FinalIndependentAuditReport:
    audit_id: str
    source_report_sha256: str
    findings: tuple[DossierAuditFinding, ...]
    expected_problem_ids: tuple[str, ...]
    audited_problem_ids: tuple[str, ...]
    integrity_pass_count: int
    integrity_fail_count: int
    external_certification_blocker_count: int
    decision: str
    report_sha256: str
    proof_validity: str = "NOT_VERIFIED"
    theorem_resolution: str = "NOT_ASSESSED"
    claim_state_mutated: bool = False


def audit_final_six_problem_dossiers(
    audit_id: str, report: SixProblemCertificationReport
) -> FinalIndependentAuditReport:
    if not isinstance(audit_id, str) or not audit_id.strip():
        raise ValueError("audit_id is required")
    validate_six_problem_final_certification_report(report)
    _sha(report.report_sha256, "source report digest")
    findings = []
    for item in report.problem_dossiers:
        problems = []
        _sha(item.package_sha256, "package digest")
        _sha(item.replay_report_sha256, "replay report digest")
        recomputed = _digest(_dossier_payload(item))
        if recomputed != item.dossier_sha256:
            problems.append("DOSSIER_DIGEST_MISMATCH")
        for field in ("reviewer_count", "organization_count", "replay_count",
                      "runner_count", "environment_count",
                      "authenticated_replay_count", "successful_replay_count"):
            value = getattr(item, field)
            if isinstance(value, bool) or not isinstance(value, int) or value < 0:
                problems.append("INVALID_COUNT:" + field)
        if item.authenticated_replay_count > item.replay_count:
            problems.append("AUTHENTICATED_REPLAY_COUNT_EXCEEDS_REPLAY_COUNT")
        if item.successful_replay_count > item.replay_count:
            problems.append("SUCCESSFUL_REPLAY_COUNT_EXCEEDS_REPLAY_COUNT")
        if item.successful_replay_count > item.authenticated_replay_count:
            problems.append("SUCCESSFUL_REPLAY_COUNT_EXCEEDS_AUTHENTICATED_REPLAY_COUNT")
        if not isinstance(item.blockers, tuple) or len(set(item.blockers)) != len(item.blockers):
            problems.append("INVALID_OR_DUPLICATE_BLOCKER_LIST")
        if _EXTERNAL_BLOCKER not in item.blockers:
            problems.append("MANDATORY_EXTERNAL_CERTIFICATION_BLOCKER_MISSING")
        expected_decision = ("DOSSIER_COMPLETE_REQUIRES_EXTERNAL_REVIEW"
                             if item.blockers == (_EXTERNAL_BLOCKER,)
                             else "BLOCKED_OR_INCOMPLETE")
        if item.dossier_decision != expected_decision:
            problems.append("DOSSIER_DECISION_CONFLICTS_WITH_BLOCKERS")
        integrity = "PASS" if not problems else "FAIL"
        findings.append(DossierAuditFinding(
            item.problem_id, integrity, item.dossier_sha256, recomputed,
            item.blockers, tuple(sorted(set(problems))),
            "STRUCTURE_INTACT_EXTERNAL_CERTIFICATION_STILL_REQUIRED" if not problems
            else "AUDIT_FAILURE_REQUIRES_REMEDIATION",
        ))
    passed = sum(x.integrity == "PASS" for x in findings)
    failed = len(findings) - passed
    ext = sum(_EXTERNAL_BLOCKER in x.inherited_blockers for x in findings)
    decision = ("SIX_DOSSIER_STRUCTURE_AUDIT_PASSED_EXTERNAL_CERTIFICATION_REQUIRED"
                if passed == 6 and failed == 0
                else "SIX_DOSSIER_STRUCTURE_AUDIT_FAILED_REMEDIATION_REQUIRED")
    payload = {
        "audit_id": audit_id,
        "source_report_sha256": report.report_sha256,
        "findings": [asdict(x) for x in findings],
        "expected_problem_ids": OPEN_PROBLEM_IDS,
        "audited_problem_ids": tuple(x.problem_id for x in findings),
        "integrity_pass_count": passed,
        "integrity_fail_count": failed,
        "external_certification_blocker_count": ext,
        "decision": decision,
        "proof_validity": "NOT_VERIFIED",
        "theorem_resolution": "NOT_ASSESSED",
        "claim_state_mutated": False,
    }
    result = FinalIndependentAuditReport(
        audit_id, report.report_sha256, tuple(findings), OPEN_PROBLEM_IDS,
        tuple(x.problem_id for x in findings), passed, failed, ext,
        decision, _digest(payload),
    )
    validate_final_independent_audit_report(result)
    return result


def validate_final_independent_audit_report(report):
    if not isinstance(report, FinalIndependentAuditReport):
        raise ValueError("FinalIndependentAuditReport required")
    if not report.audit_id.strip():
        raise ValueError("audit_id is required")
    _sha(report.source_report_sha256, "source report digest")
    if report.expected_problem_ids != OPEN_PROBLEM_IDS:
        raise ValueError("canonical six-problem registry mismatch")
    if tuple(x.problem_id for x in report.findings) != OPEN_PROBLEM_IDS:
        raise ValueError("audit must contain all six dossiers in canonical order")
    if report.audited_problem_ids != OPEN_PROBLEM_IDS:
        raise ValueError("audited problem coverage mismatch")
    if report.integrity_pass_count + report.integrity_fail_count != 6:
        raise ValueError("audit counts do not reconcile")
    if report.integrity_pass_count != sum(x.integrity == "PASS" for x in report.findings):
        raise ValueError("integrity pass count mismatch")
    if report.integrity_fail_count != sum(x.integrity == "FAIL" for x in report.findings):
        raise ValueError("integrity fail count mismatch")
    if report.external_certification_blocker_count != sum(
        _EXTERNAL_BLOCKER in x.inherited_blockers for x in report.findings
    ):
        raise ValueError("external certification blocker count mismatch")
    if (report.proof_validity, report.theorem_resolution, report.claim_state_mutated) != (
        "NOT_VERIFIED", "NOT_ASSESSED", False
    ):
        raise ValueError("audit cannot promote theorem proof state")
    expected = ("SIX_DOSSIER_STRUCTURE_AUDIT_PASSED_EXTERNAL_CERTIFICATION_REQUIRED"
                if report.integrity_pass_count == 6 else
                "SIX_DOSSIER_STRUCTURE_AUDIT_FAILED_REMEDIATION_REQUIRED")
    if report.decision != expected:
        raise ValueError("audit decision conflicts with findings")
    payload = {
        "audit_id": report.audit_id,
        "source_report_sha256": report.source_report_sha256,
        "findings": [asdict(x) for x in report.findings],
        "expected_problem_ids": report.expected_problem_ids,
        "audited_problem_ids": report.audited_problem_ids,
        "integrity_pass_count": report.integrity_pass_count,
        "integrity_fail_count": report.integrity_fail_count,
        "external_certification_blocker_count": report.external_certification_blocker_count,
        "decision": report.decision,
        "proof_validity": report.proof_validity,
        "theorem_resolution": report.theorem_resolution,
        "claim_state_mutated": report.claim_state_mutated,
    }
    if _digest(payload) != report.report_sha256:
        raise ValueError("audit report digest mismatch")
    return True
