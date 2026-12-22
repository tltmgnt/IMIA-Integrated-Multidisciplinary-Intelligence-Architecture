"""Six-problem final certification dossier aggregator (Milestone 198).

This is a conservative dossier-completeness gate, not a theorem prover or
certification authority. It consumes the final portfolio, external package
summary, and one signed Lean replay report per open problem. Reviewer identity,
reviewer competence, organizational independence, and equivalence between a
Lean declaration and the intended Millennium statement remain external duties.
"""
from dataclasses import asdict, dataclass
import hashlib
import json
import re
from typing import Iterable

from .end_to_end_millennium_validation import OPEN_PROBLEM_IDS
from .final_research_portfolio_evaluation import (
    FinalResearchPortfolioReport, validate_final_research_portfolio_report,
)
from .external_mathematical_proof_acceptance import (
    ExternalProofAcceptanceReport, validate_external_proof_acceptance_report,
)
from .independent_kernel_replay_197 import (
    IndependentReplayReport, validate_replay_report,
)

_SHA = re.compile(r"^[0-9a-f]{64}$")


def _canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False, default=str).encode("utf-8")


def _digest(value):
    return hashlib.sha256(_canonical(value)).hexdigest()


def _sha(value, name):
    if not isinstance(value, str) or not _SHA.fullmatch(value):
        raise ValueError(name + " must be lowercase SHA-256")


@dataclass(frozen=True)
class ProblemCertificationDossier:
    problem_id: str
    portfolio_decision: str
    package_decision: str
    replay_decision: str
    package_sha256: str
    replay_report_sha256: str
    reviewer_count: int
    organization_count: int
    replay_count: int
    runner_count: int
    environment_count: int
    authenticated_replay_count: int
    successful_replay_count: int
    blockers: tuple[str, ...]
    dossier_decision: str
    dossier_sha256: str


@dataclass(frozen=True)
class SixProblemCertificationReport:
    portfolio_id: str
    final_portfolio_sha256: str
    external_acceptance_sha256: str
    problem_dossiers: tuple[ProblemCertificationDossier, ...]
    expected_problem_ids: tuple[str, ...]
    covered_problem_ids: tuple[str, ...]
    missing_problem_ids: tuple[str, ...]
    complete_dossier_count: int
    blocked_dossier_count: int
    decision: str
    report_sha256: str
    proof_validity: str = "NOT_VERIFIED"
    theorem_resolution: str = "NOT_ASSESSED"
    claim_state_mutated: bool = False


def evaluate_six_problem_final_certification(
    final_portfolio: FinalResearchPortfolioReport,
    external_acceptance: ExternalProofAcceptanceReport,
    replay_reports: Iterable[IndependentReplayReport],
) -> SixProblemCertificationReport:
    """Build six auditable dossiers; never promotes a theorem to proven."""
    validate_final_research_portfolio_report(final_portfolio)
    validate_external_proof_acceptance_report(external_acceptance)
    _sha(final_portfolio.report_sha256, "final portfolio report digest")
    if external_acceptance.final_portfolio_sha256 != final_portfolio.report_sha256:
        raise ValueError("external package summary is not bound to this exact final portfolio")
    if final_portfolio.expected_problem_ids != OPEN_PROBLEM_IDS:
        raise ValueError("final portfolio does not cover canonical six open problems")
    rows = tuple(replay_reports)
    by_problem = {}
    for report in rows:
        validate_replay_report(report)
        if report.problem_id in by_problem:
            raise ValueError("duplicate independent replay report for a problem")
        by_problem[report.problem_id] = report
    if len(rows) != len(OPEN_PROBLEM_IDS) or set(by_problem) != set(OPEN_PROBLEM_IDS):
        raise ValueError("exactly one independent replay report per open problem is required")

    portfolio_by = {x.problem_id: x for x in final_portfolio.problem_decisions}
    package_by = {x.problem_id: x for x in external_acceptance.assessments}
    dossiers = []
    for problem_id in OPEN_PROBLEM_IDS:
        portfolio = portfolio_by[problem_id]
        package = package_by[problem_id]
        replay = by_problem[problem_id]
        blockers = []
        if portfolio.decision != "READY_FOR_FINAL_EXTERNAL_MATHEMATICAL_REVIEW":
            blockers.append("FINAL_PORTFOLIO_PROBLEM_NOT_REVIEW_READY")
        if package.decision != "COMPLETE_UNAUTHENTICATED_REVIEW_PACKAGE" or package.blockers:
            blockers.append("EXTERNAL_PROOF_PACKAGE_INCOMPLETE")
        if replay.decision != "SIGNED_REPLAY_EVIDENCE_RECORDED_REQUIRES_EXTERNAL_KERNEL_AND_PROOF_REVIEW":
            blockers.append("INDEPENDENT_KERNEL_REPLAY_NOT_READY")
        if (replay.proof_validity, replay.theorem_resolution, replay.claim_state_mutated) != ("NOT_VERIFIED", "NOT_ASSESSED", False):
            blockers.append("REPLAY_REPORT_VIOLATES_PROOF_STATE_INVARIANTS")
        if replay.runner_count < 2 or replay.organization_count < 2 or replay.environment_count < 2 or len(replay.assessments) < 2:
            blockers.append("INSUFFICIENT_DECLARED_REPLAY_DIVERSITY")
        if not all(x.authenticated and x.execution_accepted and x.exact_binding and not x.blockers for x in replay.assessments):
            blockers.append("REPLAY_RECEIPT_AUTHENTICATION_EXECUTION_OR_BINDING_FAILED")
        if (replay.statement_id == "" or replay.statement_version < 1):
            blockers.append("REPLAY_STATEMENT_BINDING_MISSING")
        # The #196 aggregate deliberately labels its packages unauthenticated.
        # Its summary omits per-package statement/artifact digests, so the
        # aggregator cannot claim cross-module artifact equivalence.
        blockers.append("EXTERNAL_REVIEWER_IDENTITY_AND_PACKAGE_ARTIFACT_EQUIVALENCE_REQUIRE_EXTERNAL_AUDIT")
        blockers = tuple(sorted(set(blockers)))
        decision = "DOSSIER_COMPLETE_REQUIRES_EXTERNAL_REVIEW" if len(blockers) == 1 else "BLOCKED_OR_INCOMPLETE"
        payload = {
            "problem_id": problem_id,
            "portfolio_decision": portfolio.decision,
            "package_decision": package.decision,
            "replay_decision": replay.decision,
            "package_sha256": package.package_sha256,
            "replay_report_sha256": replay.report_sha256,
            "reviewer_count": package.reviewer_count,
            "organization_count": package.organization_count,
            "replay_count": package.replay_count,
            "runner_count": replay.runner_count,
            "environment_count": replay.environment_count,
            "authenticated_replay_count": sum(x.authenticated for x in replay.assessments),
            "successful_replay_count": sum(x.execution_accepted for x in replay.assessments),
            "blockers": blockers,
            "dossier_decision": decision,
        }
        dossiers.append(ProblemCertificationDossier(
            problem_id, portfolio.decision, package.decision, replay.decision,
            package.package_sha256, replay.report_sha256,
            package.reviewer_count, package.organization_count,
            package.replay_count, replay.runner_count, replay.environment_count,
            payload["authenticated_replay_count"], payload["successful_replay_count"],
            blockers, decision, _digest(payload),
        ))
    complete = sum(x.dossier_decision == "DOSSIER_COMPLETE_REQUIRES_EXTERNAL_REVIEW" for x in dossiers)
    missing = tuple(x for x in OPEN_PROBLEM_IDS if x not in by_problem)
    decision = ("SIX_PROBLEM_DOSSIERS_ASSEMBLED_REQUIRES_EXTERNAL_AUTHENTICATION_AND_HUMAN_CERTIFICATION"
                if complete == 6 and not missing else
                "SIX_PROBLEM_FINAL_REVIEW_BLOCKED_OR_INCOMPLETE")
    payload = {
        "portfolio_id": final_portfolio.portfolio_id,
        "final_portfolio_sha256": final_portfolio.report_sha256,
        "external_acceptance_sha256": external_acceptance.report_sha256,
        "problem_dossiers": [asdict(x) for x in dossiers],
        "expected_problem_ids": OPEN_PROBLEM_IDS,
        "covered_problem_ids": tuple(x.problem_id for x in dossiers),
        "missing_problem_ids": missing,
        "complete_dossier_count": complete,
        "blocked_dossier_count": len(dossiers) - complete,
        "decision": decision,
        "proof_validity": "NOT_VERIFIED",
        "theorem_resolution": "NOT_ASSESSED",
        "claim_state_mutated": False,
    }
    report = SixProblemCertificationReport(
        final_portfolio.portfolio_id, final_portfolio.report_sha256,
        external_acceptance.report_sha256, tuple(dossiers), OPEN_PROBLEM_IDS,
        tuple(x.problem_id for x in dossiers), missing, complete,
        len(dossiers) - complete, decision, _digest(payload),
    )
    validate_six_problem_final_certification_report(report)
    return report


def validate_six_problem_final_certification_report(report):
    if not isinstance(report, SixProblemCertificationReport):
        raise ValueError("SixProblemCertificationReport required")
    if report.expected_problem_ids != OPEN_PROBLEM_IDS:
        raise ValueError("canonical open-problem registry mismatch")
    if tuple(x.problem_id for x in report.problem_dossiers) != OPEN_PROBLEM_IDS:
        raise ValueError("dossiers must cover all six problems in canonical order")
    if report.covered_problem_ids != OPEN_PROBLEM_IDS or report.missing_problem_ids:
        raise ValueError("dossier coverage mismatch")
    if report.complete_dossier_count + report.blocked_dossier_count != 6:
        raise ValueError("dossier counts do not reconcile")
    for item in report.problem_dossiers:
        _sha(item.package_sha256, "package digest")
        _sha(item.replay_report_sha256, "replay report digest")
        _sha(item.dossier_sha256, "dossier digest")
        if item.dossier_decision not in {"DOSSIER_COMPLETE_REQUIRES_EXTERNAL_REVIEW", "BLOCKED_OR_INCOMPLETE"}:
            raise ValueError("unsupported dossier decision")
        if not item.blockers and item.dossier_decision != "DOSSIER_COMPLETE_REQUIRES_EXTERNAL_REVIEW":
            raise ValueError("clear dossier must be marked complete for external review")
        if item.blockers and item.dossier_decision != "BLOCKED_OR_INCOMPLETE" and len(item.blockers) != 1:
            raise ValueError("blocked dossier decision mismatch")
    if (report.proof_validity, report.theorem_resolution, report.claim_state_mutated) != ("NOT_VERIFIED", "NOT_ASSESSED", False):
        raise ValueError("final dossier cannot promote theorem truth or mutate claims")
    payload = {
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
    if _digest(payload) != report.report_sha256:
        raise ValueError("final certification report digest mismatch")
    expected = ("SIX_PROBLEM_DOSSIERS_ASSEMBLED_REQUIRES_EXTERNAL_AUTHENTICATION_AND_HUMAN_CERTIFICATION"
                if report.complete_dossier_count == 6 else
                "SIX_PROBLEM_FINAL_REVIEW_BLOCKED_OR_INCOMPLETE")
    if report.decision != expected:
        raise ValueError("portfolio decision does not match dossier counts")
    return True
