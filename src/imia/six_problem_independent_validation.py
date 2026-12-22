"""Portfolio assessment of authenticated independent validation across six open problems.

Consumes authenticated review/reproduction reports produced by the existing
trust-policy boundary. It validates exact problem/statement/candidate/evidence
bindings, rejects reused report/evidence identities and review disagreement,
and never upgrades theorem truth.
"""
from dataclasses import asdict, dataclass
import hashlib
import json
from typing import Iterable

from .millennium_adapters import OPEN, get_problem_adapter, list_problem_adapters
from .authenticated_independent_verification import (
    AuthenticatedVerificationReport,
    validate_authenticated_verification_report,
)

def _canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False, default=str).encode("utf-8")

def _digest(value):
    return hashlib.sha256(_canonical(value)).hexdigest()

def _required(value, name):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(name + " is required")

@dataclass(frozen=True)
class ProblemValidationInput:
    problem_id: str
    statement_id: str
    statement_version: int
    candidate_id: str
    evidence_sha256: str
    authenticated_report: AuthenticatedVerificationReport

    def validate(self):
        adapter = get_problem_adapter(self.problem_id)
        if adapter.status != OPEN:
            raise ValueError("only canonical open Millennium problems are eligible")
        for name in ("statement_id", "candidate_id"):
            _required(getattr(self, name), name)
        if isinstance(self.statement_version, bool) or not isinstance(self.statement_version, int) or self.statement_version < 1:
            raise ValueError("statement_version must be a positive integer")
        if not isinstance(self.evidence_sha256, str) or len(self.evidence_sha256) != 64 or any(c not in "0123456789abcdef" for c in self.evidence_sha256):
            raise ValueError("evidence_sha256 must be lowercase SHA-256")
        if not isinstance(self.authenticated_report, AuthenticatedVerificationReport):
            raise ValueError("AuthenticatedVerificationReport required")
        validate_authenticated_independent_verification_report(self.authenticated_report)
        report = self.authenticated_report
        underlying = report.underlying_report
        if underlying.case_count < 1 or len(underlying.assessments) != underlying.case_count:
            raise ValueError("problem report must contain complete case assessments")
        if report.signed_review_count < 2 or len(report.authenticated_reviewer_ids) < 2:
            raise ValueError("at least two authenticated reviewers are required")
        if len(report.authenticated_organizations) < 2:
            raise ValueError("reviewers must represent at least two organizations")
        if report.signed_reproduction_count < 2 or len(report.authenticated_runner_ids) < 2:
            raise ValueError("at least two authenticated reproduction runners are required")
        if len(report.authenticated_environment_ids) < 2:
            raise ValueError("reproductions must cover at least two environments")
        for row in underlying.assessments:
            if (row.statement_id, row.statement_version, row.candidate_id, row.evidence_sha256) != (
                self.statement_id, self.statement_version, self.candidate_id, self.evidence_sha256
            ):
                raise ValueError("case assessment does not match exact problem statement/candidate/evidence binding")
            if row.review_status != "REVIEW_READY":
                raise ValueError("review disagreement, rejection, or insufficient review blocks validation")
            if row.reproduction_status != "REPRODUCED":
                raise ValueError("independent reproduction is incomplete or inconsistent")
            if row.unresolved_issues:
                raise ValueError("case assessment contains unresolved issues")
        if underlying.review_ready_case_count != underlying.case_count or underlying.reproduced_case_count != underlying.case_count:
            raise ValueError("all cases must be independently reviewed and reproduced")
        if underlying.blocked_case_count or underlying.challenged_case_count or underlying.rejected_case_count:
            raise ValueError("blocked, challenged, or rejected cases prevent portfolio acceptance")
        return self

@dataclass(frozen=True)
class ProblemValidationResult:
    problem_id: str
    statement_id: str
    statement_version: int
    candidate_id: str
    evidence_sha256: str
    authenticated_report_sha256: str
    case_count: int
    reviewer_ids: tuple[str, ...]
    organizations: tuple[str, ...]
    runner_ids: tuple[str, ...]
    environment_ids: tuple[str, ...]
    decision: str
    result_sha256: str

@dataclass(frozen=True)
class SixProblemIndependentValidationReport:
    portfolio_id: str
    problem_results: tuple[ProblemValidationResult, ...]
    expected_problem_ids: tuple[str, ...]
    validated_problem_count: int
    blocked_problem_count: int
    reused_evidence_count: int
    cross_problem_identity_overlap_count: int
    decision: str
    report_sha256: str
    proof_validity: str = "NOT_VERIFIED"
    theorem_resolution: str = "NOT_ASSESSED"
    claim_state_mutated: bool = False

def assess_six_problem_independent_validation(
    portfolio_id: str,
    problem_inputs: Iterable[ProblemValidationInput],
) -> SixProblemIndependentValidationReport:
    _required(portfolio_id, "portfolio_id")
    expected = tuple(x.problem_id for x in list_problem_adapters(include_solved=False))
    rows = tuple(problem_inputs)
    if len(rows) != len(expected):
        raise ValueError("exactly six open-problem validation inputs are required")
    ids = [x.problem_id for x in rows]
    if len(ids) != len(set(ids)):
        raise ValueError("duplicate problem validation input")
    if set(ids) != set(expected):
        raise ValueError("portfolio must contain exactly the six canonical open problems")
    for row in rows:
        row.validate()
    report_digests = [x.authenticated_report.report_sha256 for x in rows]
    evidence_digests = [x.evidence_sha256 for x in rows]
    if len(report_digests) != len(set(report_digests)):
        raise ValueError("authenticated report reuse across problems is forbidden")
    reused = len(evidence_digests) - len(set(evidence_digests))
    if reused:
        raise ValueError("evidence digest reuse across problems is forbidden")
    # Reviewer identities may legitimately review multiple mathematical areas;
    # disagreement is evaluated within each case by the authenticated upstream report.
    all_reviewers = [x for row in rows for x in row.authenticated_report.authenticated_reviewer_ids]
    all_runners = [x for row in rows for x in row.authenticated_report.authenticated_runner_ids]
    identity_overlap = (len(all_reviewers) - len(set(all_reviewers))) + (len(all_runners) - len(set(all_runners)))
    results = []
    for row in sorted(rows, key=lambda x: x.problem_id):
        report = row.authenticated_report
        underlying = report.underlying_report
        payload = {
            "problem_id": row.problem_id, "statement_id": row.statement_id,
            "statement_version": row.statement_version, "candidate_id": row.candidate_id,
            "evidence_sha256": row.evidence_sha256,
            "authenticated_report_sha256": report.report_sha256,
            "case_count": underlying.case_count,
            "reviewer_ids": report.authenticated_reviewer_ids,
            "organizations": report.authenticated_organizations,
            "runner_ids": report.authenticated_runner_ids,
            "environment_ids": report.authenticated_environment_ids,
            "decision": "INDEPENDENT_VALIDATION_CONFIRMED_REQUIRES_FINAL_PROOF_REVIEW",
        }
        results.append(ProblemValidationResult(
            row.problem_id, row.statement_id, row.statement_version, row.candidate_id,
            row.evidence_sha256, report.report_sha256, underlying.case_count,
            report.authenticated_reviewer_ids, report.authenticated_organizations,
            report.authenticated_runner_ids, report.authenticated_environment_ids,
            payload["decision"], _digest(payload)))
    payload = {
        "portfolio_id": portfolio_id, "problem_results": [asdict(x) for x in results],
        "expected_problem_ids": expected, "validated_problem_count": len(results),
        "blocked_problem_count": 0, "reused_evidence_count": reused,
        "cross_problem_identity_overlap_count": identity_overlap,
        "decision": "SIX_PROBLEM_INDEPENDENT_VALIDATION_CONFIRMED_REQUIRES_FINAL_PROOF_REVIEW",
        "proof_validity": "NOT_VERIFIED", "theorem_resolution": "NOT_ASSESSED",
        "claim_state_mutated": False,
    }
    result = SixProblemIndependentValidationReport(
        portfolio_id, tuple(results), expected, len(results), 0, reused,
        identity_overlap, payload["decision"], _digest(payload))
    validate_six_problem_independent_validation_report(result)
    return result

def validate_six_problem_independent_validation_report(report):
    if not isinstance(report, SixProblemIndependentValidationReport):
        raise ValueError("SixProblemIndependentValidationReport required")
    expected = tuple(x.problem_id for x in list_problem_adapters(include_solved=False))
    if report.expected_problem_ids != expected:
        raise ValueError("canonical six-problem registry mismatch")
    if tuple(x.problem_id for x in report.problem_results) != tuple(sorted(expected)):
        raise ValueError("problem results must be unique and deterministically ordered")
    if report.validated_problem_count != len(report.problem_results) or report.blocked_problem_count != 0:
        raise ValueError("portfolio counts are inconsistent")
    if report.reused_evidence_count != 0:
        raise ValueError("portfolio cannot reuse evidence across problems")
    if (report.proof_validity, report.theorem_resolution, report.claim_state_mutated) != ("NOT_VERIFIED", "NOT_ASSESSED", False):
        raise ValueError("independent validation cannot promote theorem state")
    for item in report.problem_results:
        payload = {
            "problem_id": item.problem_id, "statement_id": item.statement_id,
            "statement_version": item.statement_version, "candidate_id": item.candidate_id,
            "evidence_sha256": item.evidence_sha256,
            "authenticated_report_sha256": item.authenticated_report_sha256,
            "case_count": item.case_count, "reviewer_ids": item.reviewer_ids,
            "organizations": item.organizations, "runner_ids": item.runner_ids,
            "environment_ids": item.environment_ids, "decision": item.decision,
        }
        if _digest(payload) != item.result_sha256:
            raise ValueError("problem result digest mismatch")
        if item.decision != "INDEPENDENT_VALIDATION_CONFIRMED_REQUIRES_FINAL_PROOF_REVIEW":
            raise ValueError("unsupported problem validation decision")
    payload = {k: v for k, v in asdict(report).items() if k != "report_sha256"}
    if _digest(payload) != report.report_sha256:
        raise ValueError("portfolio report digest mismatch")
    return True

# Local alias keeps the validation boundary explicit and easy to mock in tests.
validate_authenticated_independent_verification_report = validate_authenticated_verification_report
