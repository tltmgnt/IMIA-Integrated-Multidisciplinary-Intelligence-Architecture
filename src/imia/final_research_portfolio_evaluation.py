"""Final six-problem research portfolio gate.

Combines existing end-to-end final evaluation, authenticated independent
validation, and per-problem evidence-bound gap-closure benchmarks. This is a
review-readiness report only; it cannot certify a mathematical theorem.
"""
from dataclasses import asdict, dataclass
import hashlib
import json
from typing import Iterable

from .end_to_end_millennium_validation import OPEN_PROBLEM_IDS
from .millennium_final_system_evaluation import (
    MillenniumFinalEvaluationReport, validate_millennium_final_evaluation,
)
from .six_problem_independent_validation import (
    SixProblemIndependentValidationReport,
    validate_six_problem_independent_validation_report,
)
from .gap_closure_benchmark import (
    GapClosureBenchmarkReport, validate_gap_closure_benchmark_report,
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
class ProblemPortfolioDecision:
    problem_id: str
    final_evaluation_decision: str
    independent_validation_decision: str
    gap_closure_decision: str
    unresolved_gap_count: int
    verified_gap_evidence_count: int
    unsupported_closure_count: int
    blockers: tuple[str, ...]
    decision: str
    assessment_sha256: str

@dataclass(frozen=True)
class FinalResearchPortfolioReport:
    portfolio_id: str
    final_evaluation_sha256: str
    independent_validation_sha256: str
    problem_decisions: tuple[ProblemPortfolioDecision, ...]
    expected_problem_ids: tuple[str, ...]
    covered_problem_ids: tuple[str, ...]
    missing_problem_ids: tuple[str, ...]
    review_ready_problem_count: int
    blocked_problem_count: int
    total_unresolved_gap_count: int
    total_verified_gap_evidence_count: int
    total_unsupported_closure_count: int
    decision: str
    report_sha256: str
    proof_validity: str = "NOT_VERIFIED"
    theorem_resolution: str = "NOT_ASSESSED"
    claim_state_mutated: bool = False

def evaluate_final_research_portfolio(
    portfolio_id: str,
    final_evaluation: MillenniumFinalEvaluationReport,
    independent_validation: SixProblemIndependentValidationReport,
    gap_closure_reports: Iterable[GapClosureBenchmarkReport],
) -> FinalResearchPortfolioReport:
    _required(portfolio_id, "portfolio_id")
    validate_millennium_final_evaluation(final_evaluation)
    validate_six_problem_independent_validation_report(independent_validation)
    if final_evaluation.expected_problem_ids != OPEN_PROBLEM_IDS:
        raise ValueError("final evaluation does not match canonical six-problem registry")
    if independent_validation.expected_problem_ids != OPEN_PROBLEM_IDS:
        raise ValueError("independent validation does not match canonical six-problem registry")
    rows = tuple(gap_closure_reports)
    for row in rows:
        validate_gap_closure_benchmark_report(row)
    by_problem = {}
    for row in rows:
        if row.problem_id in by_problem:
            raise ValueError("only one portfolio gap-closure report per problem is allowed")
        by_problem[row.problem_id] = row
    if set(by_problem) != set(OPEN_PROBLEM_IDS):
        raise ValueError("exactly one gap-closure benchmark is required for each open problem")
    final_by_problem = {x.problem_id: x for x in final_evaluation.assessments}
    independent_by_problem = {x.problem_id: x for x in independent_validation.problem_results}
    results = []
    for problem_id in OPEN_PROBLEM_IDS:
        final = final_by_problem[problem_id]
        independent = independent_by_problem[problem_id]
        gap = by_problem[problem_id]
        blockers = []
        if final.decision != "ELIGIBLE_FOR_FINAL_HUMAN_MATHEMATICAL_REVIEW":
            blockers.append("FINAL_SYSTEM_EVALUATION_NOT_REVIEW_READY")
        if independent.decision != "INDEPENDENT_VALIDATION_CONFIRMED_REQUIRES_FINAL_PROOF_REVIEW":
            blockers.append("INDEPENDENT_VALIDATION_NOT_CONFIRMED")
        if gap.unsupported_disappearance_count:
            blockers.append("UNSUPPORTED_GAP_CLOSURE_CLAIMS_PRESENT")
        if gap.unresolved_gap_count:
            blockers.append("UNRESOLVED_GAPS_REMAIN")
        if gap.decision == "GAP_CLOSURE_BENCHMARK_BLOCKED_UNSUPPORTED_DISAPPEARANCE":
            blockers.append("GAP_CLOSURE_BENCHMARK_BLOCKED")
        if (gap.statement_id != independent.statement_id
                or gap.statement_version != independent.statement_version):
            blockers.append("GAP_AND_INDEPENDENT_VALIDATION_STATEMENT_BINDING_MISMATCH")
        if final.problem_id != gap.problem_id:
            blockers.append("FINAL_EVALUATION_PROBLEM_BINDING_MISMATCH")
        blockers = tuple(sorted(set(blockers)))
        decision = "READY_FOR_FINAL_EXTERNAL_MATHEMATICAL_REVIEW" if not blockers else "BLOCKED_OR_INCOMPLETE"
        payload = {
            "problem_id": problem_id,
            "final_evaluation_decision": final.decision,
            "independent_validation_decision": independent.decision,
            "gap_closure_decision": gap.decision,
            "unresolved_gap_count": gap.unresolved_gap_count,
            "verified_gap_evidence_count": gap.verified_closure_count,
            "unsupported_closure_count": gap.unsupported_disappearance_count,
            "blockers": blockers, "decision": decision,
        }
        results.append(ProblemPortfolioDecision(
            problem_id, final.decision, independent.decision, gap.decision,
            gap.unresolved_gap_count, gap.verified_closure_count,
            gap.unsupported_disappearance_count, blockers, decision, _digest(payload)))
    ready = sum(x.decision == "READY_FOR_FINAL_EXTERNAL_MATHEMATICAL_REVIEW" for x in results)
    unresolved = sum(x.unresolved_gap_count for x in results)
    verified = sum(x.verified_gap_evidence_count for x in results)
    unsupported = sum(x.unsupported_closure_count for x in results)
    covered = tuple(x for x in OPEN_PROBLEM_IDS if x in by_problem)
    missing = tuple(x for x in OPEN_PROBLEM_IDS if x not in by_problem)
    decision = ("SIX_PROBLEM_PORTFOLIO_READY_FOR_FINAL_EXTERNAL_MATHEMATICAL_REVIEW"
                if ready == 6 and not missing else
                "SIX_PROBLEM_PORTFOLIO_REQUIRES_FURTHER_EVIDENCE")
    payload = {
        "portfolio_id": portfolio_id,
        "final_evaluation_sha256": final_evaluation.report_sha256,
        "independent_validation_sha256": independent_validation.report_sha256,
        "problem_decisions": [asdict(x) for x in results],
        "expected_problem_ids": OPEN_PROBLEM_IDS,
        "covered_problem_ids": covered, "missing_problem_ids": missing,
        "review_ready_problem_count": ready, "blocked_problem_count": 6-ready,
        "total_unresolved_gap_count": unresolved,
        "total_verified_gap_evidence_count": verified,
        "total_unsupported_closure_count": unsupported,
        "decision": decision, "proof_validity": "NOT_VERIFIED",
        "theorem_resolution": "NOT_ASSESSED", "claim_state_mutated": False,
    }
    report = FinalResearchPortfolioReport(
        portfolio_id, final_evaluation.report_sha256,
        independent_validation.report_sha256, tuple(results), OPEN_PROBLEM_IDS,
        covered, missing, ready, 6-ready, unresolved, verified, unsupported,
        decision, _digest(payload))
    validate_final_research_portfolio_report(report)
    return report

def validate_final_research_portfolio_report(report):
    if not isinstance(report, FinalResearchPortfolioReport):
        raise ValueError("FinalResearchPortfolioReport required")
    _required(report.portfolio_id, "portfolio_id")
    if report.expected_problem_ids != OPEN_PROBLEM_IDS:
        raise ValueError("canonical six-problem registry mismatch")
    ids = tuple(x.problem_id for x in report.problem_decisions)
    if len(ids) != 6 or set(ids) != set(OPEN_PROBLEM_IDS) or len(set(ids)) != len(ids):
        raise ValueError("portfolio must contain every open problem exactly once")
    if report.covered_problem_ids != OPEN_PROBLEM_IDS or report.missing_problem_ids:
        raise ValueError("portfolio coverage is incomplete")
    for item in report.problem_decisions:
        payload = {
            "problem_id": item.problem_id,
            "final_evaluation_decision": item.final_evaluation_decision,
            "independent_validation_decision": item.independent_validation_decision,
            "gap_closure_decision": item.gap_closure_decision,
            "unresolved_gap_count": item.unresolved_gap_count,
            "verified_gap_evidence_count": item.verified_gap_evidence_count,
            "unsupported_closure_count": item.unsupported_closure_count,
            "blockers": item.blockers, "decision": item.decision,
        }
        if _digest(payload) != item.assessment_sha256:
            raise ValueError("problem portfolio assessment digest mismatch")
        if item.unresolved_gap_count < 0 or item.verified_gap_evidence_count < 0 or item.unsupported_closure_count < 0:
            raise ValueError("portfolio gap counts cannot be negative")
        expected = "READY_FOR_FINAL_EXTERNAL_MATHEMATICAL_REVIEW" if not item.blockers else "BLOCKED_OR_INCOMPLETE"
        if item.decision != expected:
            raise ValueError("problem portfolio decision conflicts with blockers")
    ready = sum(x.decision == "READY_FOR_FINAL_EXTERNAL_MATHEMATICAL_REVIEW" for x in report.problem_decisions)
    if report.review_ready_problem_count != ready or report.blocked_problem_count != 6-ready:
        raise ValueError("portfolio decision counts mismatch")
    if report.total_unresolved_gap_count != sum(x.unresolved_gap_count for x in report.problem_decisions):
        raise ValueError("unresolved gap aggregate mismatch")
    if report.total_verified_gap_evidence_count != sum(x.verified_gap_evidence_count for x in report.problem_decisions):
        raise ValueError("verified evidence aggregate mismatch")
    if report.total_unsupported_closure_count != sum(x.unsupported_closure_count for x in report.problem_decisions):
        raise ValueError("unsupported closure aggregate mismatch")
    expected_decision = ("SIX_PROBLEM_PORTFOLIO_READY_FOR_FINAL_EXTERNAL_MATHEMATICAL_REVIEW"
                         if ready == 6 and not report.missing_problem_ids else
                         "SIX_PROBLEM_PORTFOLIO_REQUIRES_FURTHER_EVIDENCE")
    if report.decision != expected_decision:
        raise ValueError("portfolio decision mismatch")
    if (report.proof_validity, report.theorem_resolution, report.claim_state_mutated) != ("NOT_VERIFIED", "NOT_ASSESSED", False):
        raise ValueError("portfolio evaluation cannot promote theorem proof state")
    payload = {k:v for k,v in asdict(report).items() if k != "report_sha256"}
    if _digest(payload) != report.report_sha256:
        raise ValueError("portfolio report digest mismatch")
    return True
