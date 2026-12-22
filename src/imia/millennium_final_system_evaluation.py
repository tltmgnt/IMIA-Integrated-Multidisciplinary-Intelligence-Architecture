"""Final evidence-aware evaluation across the six open Millennium campaigns.

This is an integration and reporting gate. It does not prove theorems, launch
agents, execute Lean, or independently inspect evidence artifacts.
"""
from dataclasses import asdict, dataclass
import hashlib
import json
from typing import Iterable

from .end_to_end_millennium_validation import (
    OPEN_PROBLEM_IDS, PortfolioValidation, validate_portfolio_report,
)
from .millennium_discovery_benchmark import (
    MillenniumBenchmarkReport, validate_millennium_benchmark_report,
)
from .end_to_end_proof_assurance import (
    ProofAssuranceReport, validate_proof_assurance_report,
)
from .independent_reproduction_portfolio import (
    IndependentReproductionPortfolio, validate_independent_reproduction_portfolio,
)

def _canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False, default=str).encode("utf-8")
def _digest(value):
    return hashlib.sha256(_canonical(value)).hexdigest()
def _required(value, name):
    if not isinstance(value, str) or not value.strip(): raise ValueError(name + " is required")

@dataclass(frozen=True)
class ProblemFinalEvidence:
    problem_id: str
    claim_id: str
    candidate_id: str
    reproduction: IndependentReproductionPortfolio

    def validate(self):
        _required(self.problem_id, "problem_id")
        _required(self.claim_id, "claim_id")
        _required(self.candidate_id, "candidate_id")
        validate_independent_reproduction_portfolio(self.reproduction)
        if self.reproduction.claim_id != self.claim_id:
            raise ValueError("reproduction portfolio claim binding mismatch")

@dataclass(frozen=True)
class ProblemFinalAssessment:
    problem_id: str
    campaign_decision: str
    research_track_coverage: float
    proof_obligation_coverage: float
    evidence_support_rate: float
    contradiction_rate: float
    inconclusive_evidence_rate: float
    reproducibility_rate: float
    independent_review_rate: float
    lean_acceptance_rate: float
    lean_rejection_rate: float
    lean_inconclusive_rate: float
    assurance_decision: str
    reproduction_decision: str
    reachable_obligations: int
    reproduced_obligations: int
    blockers: tuple[str, ...]
    decision: str
    assessment_sha256: str

@dataclass(frozen=True)
class MillenniumFinalEvaluationReport:
    evaluation_id: str
    campaign_portfolio_sha256: str
    benchmark_report_sha256: str
    proof_assurance_report_sha256: str
    assessments: tuple[ProblemFinalAssessment, ...]
    expected_problem_ids: tuple[str, ...]
    covered_problem_ids: tuple[str, ...]
    missing_problem_ids: tuple[str, ...]
    human_review_eligible_count: int
    blocked_count: int
    decision: str
    report_sha256: str
    proof_validity: str = "NOT_VERIFIED"
    theorem_resolution: str = "NOT_ASSESSED"
    claim_state_mutated: bool = False

def evaluate_millennium_final_system(
    evaluation_id: str,
    campaign_portfolio: PortfolioValidation,
    benchmark_report: MillenniumBenchmarkReport,
    proof_assurance: ProofAssuranceReport,
    problem_evidence: Iterable[ProblemFinalEvidence],
) -> MillenniumFinalEvaluationReport:
    """Integrate six campaign, benchmark, assurance, and reproduction outcomes."""
    _required(evaluation_id, "evaluation_id")
    validate_portfolio_report(campaign_portfolio)
    validate_millennium_benchmark_report(benchmark_report)
    validate_proof_assurance_report(proof_assurance)
    rows = tuple(problem_evidence)
    for item in rows: item.validate()
    by_problem = {x.problem_id: x for x in rows}
    if len(by_problem) != len(rows): raise ValueError("duplicate problem final-evidence binding")
    if set(by_problem) != set(OPEN_PROBLEM_IDS):
        raise ValueError("final evaluation requires exactly the six open Millennium problems")
    campaigns = {x.binding.problem_id: x for x in campaign_portfolio.campaign_reports}
    benchmarks = {x.problem_id: x for x in benchmark_report.results}
    assurance = {x.claim_id: x for x in proof_assurance.cases}
    if len(assurance) != len(proof_assurance.cases):
        raise ValueError("duplicate claim in proof assurance report")
    results = []
    for problem_id in OPEN_PROBLEM_IDS:
        evidence = by_problem[problem_id]
        campaign = campaigns.get(problem_id)
        benchmark = benchmarks.get(problem_id)
        blockers = []
        if campaign is None:
            blockers.append("MISSING_CAMPAIGN_REPORT")
            campaign_decision = "MISSING"
        else:
            campaign_decision = campaign.decision
            if campaign.binding.candidate_id != evidence.candidate_id:
                blockers.append("CAMPAIGN_CANDIDATE_BINDING_MISMATCH")
            if campaign_decision != "READY_FOR_EXTERNAL_HUMAN_REVIEW":
                blockers.append("CAMPAIGN_WORKFLOW_NOT_READY")
        if benchmark is None:
            blockers.append("MISSING_BENCHMARK_RESULT")
            metrics = (0.0,) * 11
        else:
            metrics = (
                benchmark.research_track_coverage, benchmark.proof_obligation_coverage,
                benchmark.evidence_support_rate, benchmark.contradiction_rate,
                benchmark.inconclusive_evidence_rate, benchmark.reproducibility_rate,
                benchmark.independent_review_rate, benchmark.lean_acceptance_rate,
                benchmark.lean_rejection_rate, benchmark.lean_inconclusive_rate,
            )
            if campaign is not None and benchmark.campaign_id != campaign.binding.campaign_id:
                blockers.append("CAMPAIGN_BENCHMARK_IDENTITY_MISMATCH")
            if benchmark.blockers:
                blockers.extend("BENCHMARK:" + x for x in benchmark.blockers)
            if benchmark.research_track_coverage < 1.0:
                blockers.append("RESEARCH_TRACK_COVERAGE_INCOMPLETE")
        assurance_case = assurance.get(evidence.claim_id)
        if assurance_case is None:
            assurance_decision = "MISSING"
            blockers.append("MISSING_PROOF_ASSURANCE_CASE")
        else:
            assurance_decision = assurance_case.final_handoff_decision
            if assurance_case.candidate_id != evidence.candidate_id:
                blockers.append("ASSURANCE_CANDIDATE_BINDING_MISMATCH")
            if assurance_decision != "READY_FOR_FINAL_HUMAN_DECISION":
                blockers.append("PROOF_ASSURANCE_NOT_READY")
        reproduction = evidence.reproduction
        reproduction_decision = reproduction.decision
        if reproduction_decision != "PORTFOLIO_REPRODUCED_INDEPENDENTLY_REQUIRES_FINAL_PROOF_REVIEW":
            blockers.append("INDEPENDENT_REPRODUCTION_NOT_CONFIRMED")
        if reproduction.reachable_obligation_count == 0:
            blockers.append("EMPTY_REACHABLE_PROOF_OBLIGATION_SET")
        if reproduction.reproduced_obligation_count != reproduction.reachable_obligation_count:
            blockers.append("NOT_ALL_REACHABLE_OBLIGATIONS_REPRODUCED")
        decision = "ELIGIBLE_FOR_FINAL_HUMAN_MATHEMATICAL_REVIEW" if not blockers else "BLOCKED_OR_INCOMPLETE"
        payload = {
            "problem_id": problem_id, "campaign_decision": campaign_decision,
            "research_track_coverage": metrics[0], "proof_obligation_coverage": metrics[1],
            "evidence_support_rate": metrics[2], "contradiction_rate": metrics[3],
            "inconclusive_evidence_rate": metrics[4], "reproducibility_rate": metrics[5],
            "independent_review_rate": metrics[6], "lean_acceptance_rate": metrics[7],
            "lean_rejection_rate": metrics[8], "lean_inconclusive_rate": metrics[9],
            "assurance_decision": assurance_decision, "reproduction_decision": reproduction_decision,
            "reachable_obligations": reproduction.reachable_obligation_count,
            "reproduced_obligations": reproduction.reproduced_obligation_count,
            "blockers": tuple(sorted(set(blockers))), "decision": decision,
        }
        results.append(ProblemFinalAssessment(
            problem_id, campaign_decision, metrics[0], metrics[1], metrics[2], metrics[3],
            metrics[4], metrics[5], metrics[6], metrics[7], metrics[8], metrics[9],
            assurance_decision, reproduction_decision,
            reproduction.reachable_obligation_count, reproduction.reproduced_obligation_count,
            tuple(sorted(set(blockers))), decision, _digest(payload)))
    covered = tuple(x for x in OPEN_PROBLEM_IDS if x in by_problem)
    missing = tuple(x for x in OPEN_PROBLEM_IDS if x not in set(covered))
    ready = sum(x.decision == "ELIGIBLE_FOR_FINAL_HUMAN_MATHEMATICAL_REVIEW" for x in results)
    blocked = len(results) - ready
    decision = "SIX_PROBLEM_PORTFOLIO_ELIGIBLE_FOR_FINAL_HUMAN_REVIEW" if ready == 6 and not missing else "SIX_PROBLEM_PORTFOLIO_REQUIRES_FURTHER_EVIDENCE"
    payload = {
        "evaluation_id": evaluation_id,
        "campaign_portfolio_sha256": campaign_portfolio.report_sha256,
        "benchmark_report_sha256": benchmark_report.report_sha256,
        "proof_assurance_report_sha256": proof_assurance.report_sha256,
        "assessments": [asdict(x) for x in results],
        "expected_problem_ids": OPEN_PROBLEM_IDS, "covered_problem_ids": covered,
        "missing_problem_ids": missing, "human_review_eligible_count": ready,
        "blocked_count": blocked, "decision": decision,
        "proof_validity": "NOT_VERIFIED", "theorem_resolution": "NOT_ASSESSED",
        "claim_state_mutated": False,
    }
    report = MillenniumFinalEvaluationReport(
        evaluation_id, campaign_portfolio.report_sha256, benchmark_report.report_sha256,
        proof_assurance.report_sha256, tuple(results), OPEN_PROBLEM_IDS, covered,
        missing, ready, blocked, decision, _digest(payload))
    validate_millennium_final_evaluation(report)
    return report

def validate_millennium_final_evaluation(report: MillenniumFinalEvaluationReport) -> None:
    if not isinstance(report, MillenniumFinalEvaluationReport):
        raise ValueError("MillenniumFinalEvaluationReport required")
    _required(report.evaluation_id, "evaluation_id")
    if report.expected_problem_ids != OPEN_PROBLEM_IDS:
        raise ValueError("canonical six-problem portfolio mismatch")
    ids = tuple(x.problem_id for x in report.assessments)
    if len(ids) != len(set(ids)) or set(ids) != set(OPEN_PROBLEM_IDS):
        raise ValueError("final evaluation must contain each open problem exactly once")
    if report.covered_problem_ids != OPEN_PROBLEM_IDS or report.missing_problem_ids:
        raise ValueError("final evaluation coverage mismatch")
    if report.human_review_eligible_count != sum(
        x.decision == "ELIGIBLE_FOR_FINAL_HUMAN_MATHEMATICAL_REVIEW" for x in report.assessments
    ):
        raise ValueError("human-review eligible count mismatch")
    if report.blocked_count != len(report.assessments) - report.human_review_eligible_count:
        raise ValueError("blocked count mismatch")
    for item in report.assessments:
        payload = {k: v for k, v in asdict(item).items() if k != "assessment_sha256"}
        if _digest(payload) != item.assessment_sha256:
            raise ValueError("problem assessment digest mismatch")
        if item.decision == "ELIGIBLE_FOR_FINAL_HUMAN_MATHEMATICAL_REVIEW" and item.blockers:
            raise ValueError("eligible problem cannot contain blockers")
    expected = ("SIX_PROBLEM_PORTFOLIO_ELIGIBLE_FOR_FINAL_HUMAN_REVIEW"
                if report.human_review_eligible_count == 6 and not report.missing_problem_ids
                else "SIX_PROBLEM_PORTFOLIO_REQUIRES_FURTHER_EVIDENCE")
    if report.decision != expected:
        raise ValueError("portfolio decision mismatch")
    if (report.proof_validity, report.theorem_resolution, report.claim_state_mutated) != (
        "NOT_VERIFIED", "NOT_ASSESSED", False
    ):
        raise ValueError("final evaluation cannot promote theorem state")
    payload = {k: v for k, v in asdict(report).items() if k != "report_sha256"}
    if _digest(payload) != report.report_sha256:
        raise ValueError("final evaluation report digest mismatch")
