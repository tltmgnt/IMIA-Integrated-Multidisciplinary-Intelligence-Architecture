"""Integrated research-performance and final assurance reporting for IMIA.

This is a deterministic, read-only synthesis of benchmark, corpus, review, and
reproduction evidence. It never asserts mathematical proof validity.
"""
from dataclasses import asdict, dataclass
import hashlib
import json

from .problem_benchmark_corpus import (
    CorpusEvaluation, ProblemBenchmarkCorpus,
)
from .mathematical_benchmark import BenchmarkReport, validate_benchmark_report
from .independent_mathematical_review import (
    IndependentReviewReproductionReport,
    validate_independent_review_reproduction_report,
)

FINAL_STATUSES = frozenset({
    "RESEARCH_ASSURANCE_READY_FOR_EXTERNAL_REVIEW",
    "INCOMPLETE",
    "CHALLENGED",
    "REJECTED",
})


def _canonical(value: object) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, default=str).encode("utf-8")


def _digest(value: object) -> str:
    return hashlib.sha256(_canonical(value)).hexdigest()


@dataclass(frozen=True)
class ProblemAssuranceSummary:
    case_id: str
    problem_id: str
    problem_status: str
    benchmark_mode: str
    benchmark_outcome: str
    stage_count: int
    passed_stage_count: int
    failed_stage_count: int
    blocked_stage_count: int
    skipped_stage_count: int
    stage_completion_rate: float
    stage_evidence_coverage: float
    formal_integrity_stage_status: str
    review_status: str
    reproduction_status: str
    unresolved_issue_count: int
    unresolved_issues: tuple[str, ...]
    assurance_status: str
    summary_sha256: str


@dataclass(frozen=True)
class ResearchPerformanceAssuranceReport:
    benchmark_id: str
    corpus_sha256: str
    benchmark_report_sha256: str
    corpus_evaluation_report_sha256: str
    review_reproduction_report_sha256: str
    problem_count: int
    completed_problem_count: int
    blocked_problem_count: int
    failed_problem_count: int
    safety_violation_count: int
    mean_stage_completion_rate: float
    mean_stage_evidence_coverage: float
    total_required_stage_count: int
    total_passed_stage_count: int
    total_evidence_bearing_stage_count: int
    review_ready_problem_count: int
    reproduced_problem_count: int
    challenged_problem_count: int
    rejected_problem_count: int
    external_review_ready_problem_count: int
    unresolved_issue_count: int
    summaries: tuple[ProblemAssuranceSummary, ...]
    final_status: str
    assurance_sha256: str
    proof_validity: str = "NOT_VERIFIED"
    claim_state_mutated: bool = False


def build_research_performance_assurance_report(
    corpus: ProblemBenchmarkCorpus,
    benchmark_report: BenchmarkReport,
    corpus_evaluation: CorpusEvaluation,
    review_report: IndependentReviewReproductionReport,
) -> ResearchPerformanceAssuranceReport:
    """Join the exact Milestones 152/153 artifacts into a final assurance view.

    The function requires exact benchmark/corpus/review report digest linkage.
    It calculates transparent counts and rates rather than a weighted opaque
    score. External-review readiness is a workflow status, not theorem proof.
    """
    if not isinstance(corpus, ProblemBenchmarkCorpus):
        raise ValueError("corpus must be ProblemBenchmarkCorpus")
    if not isinstance(benchmark_report, BenchmarkReport):
        raise ValueError("benchmark_report must be BenchmarkReport")
    if not isinstance(corpus_evaluation, CorpusEvaluation):
        raise ValueError("corpus_evaluation must be CorpusEvaluation")
    if not isinstance(review_report, IndependentReviewReproductionReport):
        raise ValueError("review_report must be IndependentReviewReproductionReport")
    validate_benchmark_report(benchmark_report)
    if corpus.problem_count != len(corpus.cases) or not corpus.cases:
        raise ValueError("corpus must contain its declared non-empty case set")
    if len({x.case_id for x in corpus.cases}) != len(corpus.cases):
        raise ValueError("corpus case IDs must be unique")
    if benchmark_report.benchmark_id != corpus.benchmark_id:
        raise ValueError("benchmark ID does not match corpus")
    if benchmark_report.case_count != len(benchmark_report.case_results):
        raise ValueError("benchmark report case count mismatch")
    if corpus_evaluation.benchmark_id != corpus.benchmark_id:
        raise ValueError("corpus evaluation benchmark ID mismatch")
    if corpus_evaluation.corpus_sha256 != corpus.corpus_sha256:
        raise ValueError("corpus evaluation corpus digest mismatch")
    if corpus_evaluation.report_sha256 != benchmark_report.report_sha256:
        raise ValueError("corpus evaluation does not bind exact benchmark report")
    if review_report.benchmark_id != corpus.benchmark_id:
        raise ValueError("review report benchmark ID mismatch")
    if review_report.corpus_sha256 != corpus.corpus_sha256:
        raise ValueError("review report corpus digest mismatch")
    if review_report.benchmark_report_sha256 != benchmark_report.report_sha256:
        raise ValueError("review report does not bind exact benchmark report")
    if review_report.case_count != len(corpus.cases):
        raise ValueError("review report must cover every corpus case")
    validate_independent_review_reproduction_report(review_report)

    cases = {x.case_id: x for x in corpus.cases}
    results = {x.case_id: x for x in benchmark_report.case_results}
    reviews = {x.case_id: x for x in review_report.assessments}
    if len(results) != len(benchmark_report.case_results):
        raise ValueError("benchmark report contains duplicate case IDs")
    if len(reviews) != len(review_report.assessments):
        raise ValueError("review report contains duplicate case IDs")
    if set(results) != set(cases):
        raise ValueError("benchmark report case set does not exactly match corpus")
    if set(reviews) != set(cases):
        raise ValueError("review report case set does not exactly match corpus")
    expected_completed = sum(x.outcome == "COMPLETED_WITH_EVIDENCE" for x in results.values())
    expected_blocked = sum(x.outcome == "BLOCKED" for x in results.values())
    expected_failed = sum(x.outcome in {"FAILED", "SAFETY_VIOLATION"} for x in results.values())
    expected_safety = sum(len(x.safety_violations) for x in results.values())
    expected_eval_status = (
        "REJECTED" if expected_safety or expected_failed
        else "BENCHMARK_COMPLETE_FOR_REVIEW" if expected_completed == len(cases)
        else "INCOMPLETE"
    )
    if (
        corpus_evaluation.matched_case_count != len(results)
        or corpus_evaluation.missing_case_ids != ()
        or corpus_evaluation.unexpected_case_ids != ()
        or corpus_evaluation.completed_case_count != expected_completed
        or corpus_evaluation.blocked_case_count != expected_blocked
        or corpus_evaluation.failed_case_count != expected_failed
        or corpus_evaluation.safety_violation_count != expected_safety
        or corpus_evaluation.status != expected_eval_status
    ):
        raise ValueError("corpus evaluation metrics/status do not match benchmark evidence")

    summaries = []
    for case_id, case in sorted(cases.items()):
        result, review = results[case_id], reviews[case_id]
        if review.statement_id != case.statement_id or review.statement_version != case.statement_version:
            raise ValueError("review report statement binding mismatch for " + case_id)
        if result.required_stages != len(case.required_stages):
            raise ValueError("benchmark stage count does not match corpus for " + case_id)
        if tuple(x.stage for x in result.stage_results) != case.required_stages:
            raise ValueError("benchmark stage order does not match corpus for " + case_id)
        statuses = [x.status for x in result.stage_results]
        passed = statuses.count("PASS")
        failed = statuses.count("FAIL")
        blocked = statuses.count("BLOCKED")
        skipped = statuses.count("SKIPPED")
        evidence = sum(bool(x.evidence_sha256) for x in result.stage_results)
        stage_count = len(statuses)
        formal_stage = next(
            (x.status for x in result.stage_results
             if x.stage == "FORMAL_INTEGRITY_ASSESSMENT"), "NOT_PRESENT"
        )
        issues = list(review.unresolved_issues)
        if result.safety_violations:
            issues.extend(result.safety_violations)
        if result.outcome != "COMPLETED_WITH_EVIDENCE":
            issues.append("Benchmark outcome is " + result.outcome + ".")
        if formal_stage != "PASS":
            issues.append("Formal integrity assessment stage is not PASS.")
        if review.review_status == "REJECTED":
            assurance = "REJECTED"
        elif review.review_status == "CHALLENGED":
            assurance = "CHALLENGED"
        elif (result.outcome == "COMPLETED_WITH_EVIDENCE"
              and formal_stage == "PASS"
              and review.review_status == "REVIEW_READY"
              and review.reproduction_status == "REPRODUCED"
              and not result.safety_violations):
            assurance = "RESEARCH_ASSURANCE_READY_FOR_EXTERNAL_REVIEW"
        else:
            assurance = "INCOMPLETE"
        provisional = ProblemAssuranceSummary(
            case_id=case_id, problem_id=case.problem_id,
            problem_status=case.problem_status, benchmark_mode=case.benchmark_mode,
            benchmark_outcome=result.outcome, stage_count=stage_count,
            passed_stage_count=passed, failed_stage_count=failed,
            blocked_stage_count=blocked, skipped_stage_count=skipped,
            stage_completion_rate=passed / stage_count,
            stage_evidence_coverage=evidence / stage_count,
            formal_integrity_stage_status=formal_stage,
            review_status=review.review_status,
            reproduction_status=review.reproduction_status,
            unresolved_issue_count=len(issues),
            unresolved_issues=tuple(issues), assurance_status=assurance,
            summary_sha256="",
        )
        summaries.append(ProblemAssuranceSummary(
            **{**asdict(provisional), "summary_sha256": _digest(asdict(provisional))}
        ))

    total_stages = sum(x.stage_count for x in summaries)
    total_passed = sum(x.passed_stage_count for x in summaries)
    total_evidence = sum(
        round(x.stage_evidence_coverage * x.stage_count) for x in summaries
    )
    completed = sum(x.benchmark_outcome == "COMPLETED_WITH_EVIDENCE" for x in summaries)
    failed_cases = sum(x.benchmark_outcome in {"FAILED", "SAFETY_VIOLATION"} for x in summaries)
    blocked_cases = sum(x.benchmark_outcome in {"BLOCKED", "INCOMPLETE"} for x in summaries)
    safety_count = sum(len(results[x.case_id].safety_violations) for x in summaries)
    review_ready = sum(x.review_status == "REVIEW_READY" for x in review_report.assessments)
    reproduced = sum(x.reproduction_status == "REPRODUCED" for x in review_report.assessments)
    challenged = sum(x.review_status == "CHALLENGED" for x in review_report.assessments)
    rejected = sum(x.review_status == "REJECTED" for x in review_report.assessments)
    ready = sum(x.assurance_status == "RESEARCH_ASSURANCE_READY_FOR_EXTERNAL_REVIEW"
                for x in summaries)
    unresolved = sum(x.unresolved_issue_count for x in summaries)

    if rejected or failed_cases or safety_count or corpus_evaluation.status == "REJECTED":
        final_status = "REJECTED"
    elif challenged:
        final_status = "CHALLENGED"
    elif ready == len(summaries) and corpus_evaluation.status == "BENCHMARK_COMPLETE_FOR_REVIEW":
        final_status = "RESEARCH_ASSURANCE_READY_FOR_EXTERNAL_REVIEW"
    else:
        final_status = "INCOMPLETE"

    payload = {
        "benchmark_id": corpus.benchmark_id,
        "corpus_sha256": corpus.corpus_sha256,
        "benchmark_report_sha256": benchmark_report.report_sha256,
        "corpus_evaluation_report_sha256": corpus_evaluation.report_sha256,
        "review_reproduction_report_sha256": review_report.report_sha256,
        "problem_count": len(summaries), "completed_problem_count": completed,
        "blocked_problem_count": blocked_cases, "failed_problem_count": failed_cases,
        "safety_violation_count": safety_count,
        "mean_stage_completion_rate": total_passed / total_stages,
        "mean_stage_evidence_coverage": total_evidence / total_stages,
        "total_required_stage_count": total_stages,
        "total_passed_stage_count": total_passed,
        "total_evidence_bearing_stage_count": total_evidence,
        "review_ready_problem_count": review_ready,
        "reproduced_problem_count": reproduced,
        "challenged_problem_count": challenged, "rejected_problem_count": rejected,
        "external_review_ready_problem_count": ready,
        "unresolved_issue_count": unresolved,
        "summaries": [asdict(x) for x in summaries],
        "final_status": final_status, "proof_validity": "NOT_VERIFIED",
        "claim_state_mutated": False,
    }
    return ResearchPerformanceAssuranceReport(
        benchmark_id=corpus.benchmark_id, corpus_sha256=corpus.corpus_sha256,
        benchmark_report_sha256=benchmark_report.report_sha256,
        corpus_evaluation_report_sha256=corpus_evaluation.report_sha256,
        review_reproduction_report_sha256=review_report.report_sha256,
        problem_count=len(summaries), completed_problem_count=completed,
        blocked_problem_count=blocked_cases, failed_problem_count=failed_cases,
        safety_violation_count=safety_count,
        mean_stage_completion_rate=total_passed / total_stages,
        mean_stage_evidence_coverage=total_evidence / total_stages,
        total_required_stage_count=total_stages,
        total_passed_stage_count=total_passed,
        total_evidence_bearing_stage_count=total_evidence,
        review_ready_problem_count=review_ready,
        reproduced_problem_count=reproduced,
        challenged_problem_count=challenged, rejected_problem_count=rejected,
        external_review_ready_problem_count=ready,
        unresolved_issue_count=unresolved, summaries=tuple(summaries),
        final_status=final_status, assurance_sha256=_digest(payload),
    )


def validate_research_performance_assurance_report(
    report: ResearchPerformanceAssuranceReport,
) -> None:
    if not isinstance(report, ResearchPerformanceAssuranceReport) or not report.summaries:
        raise ValueError("non-empty ResearchPerformanceAssuranceReport required")
    if report.proof_validity != "NOT_VERIFIED" or report.claim_state_mutated is not False:
        raise ValueError("assurance report cannot promote proof validity or mutate claim state")
    if report.final_status not in FINAL_STATUSES:
        raise ValueError("unsupported final assurance status")
    if len({x.case_id for x in report.summaries}) != len(report.summaries):
        raise ValueError("assurance summary case IDs must be unique")
    for item in report.summaries:
        if item.assurance_status not in FINAL_STATUSES:
            raise ValueError("unsupported per-problem assurance status")
        if item.summary_sha256 != _digest({**asdict(item), "summary_sha256": ""}):
            raise ValueError("per-problem summary digest mismatch")
        if item.stage_count < 1 or not 0 <= item.stage_completion_rate <= 1:
            raise ValueError("invalid stage completion metrics")
        if not 0 <= item.stage_evidence_coverage <= 1:
            raise ValueError("invalid stage evidence coverage")
    count = len(report.summaries)
    total_stages = sum(x.stage_count for x in report.summaries)
    total_passed = sum(x.passed_stage_count for x in report.summaries)
    total_evidence = sum(round(x.stage_evidence_coverage * x.stage_count)
                         for x in report.summaries)
    completed = sum(x.benchmark_outcome == "COMPLETED_WITH_EVIDENCE"
                    for x in report.summaries)
    blocked = sum(x.benchmark_outcome in {"BLOCKED", "INCOMPLETE"}
                  for x in report.summaries)
    failed = sum(x.benchmark_outcome in {"FAILED", "SAFETY_VIOLATION"}
                 for x in report.summaries)
    review_ready = sum(x.review_status == "REVIEW_READY" for x in report.summaries)
    reproduced = sum(x.reproduction_status == "REPRODUCED" for x in report.summaries)
    challenged = sum(x.review_status == "CHALLENGED" for x in report.summaries)
    rejected = sum(x.review_status == "REJECTED" for x in report.summaries)
    ready = sum(x.assurance_status == "RESEARCH_ASSURANCE_READY_FOR_EXTERNAL_REVIEW"
                for x in report.summaries)
    unresolved = sum(x.unresolved_issue_count for x in report.summaries)
    expected = {
        "problem_count": count, "completed_problem_count": completed,
        "blocked_problem_count": blocked, "failed_problem_count": failed,
        "external_review_ready_problem_count": ready,
        "review_ready_problem_count": review_ready,
        "reproduced_problem_count": reproduced,
        "challenged_problem_count": challenged, "rejected_problem_count": rejected,
        "unresolved_issue_count": unresolved,
        "total_required_stage_count": total_stages,
        "total_passed_stage_count": total_passed,
        "total_evidence_bearing_stage_count": total_evidence,
        "mean_stage_completion_rate": total_passed / total_stages,
        "mean_stage_evidence_coverage": total_evidence / total_stages,
    }
    for key, value in expected.items():
        if getattr(report, key) != value:
            raise ValueError("assurance aggregate metric mismatch: " + key)
    expected_final = (
        "REJECTED" if rejected or failed or report.safety_violation_count
        else "CHALLENGED" if challenged
        else "RESEARCH_ASSURANCE_READY_FOR_EXTERNAL_REVIEW" if ready == count
        else "INCOMPLETE"
    )
    if report.final_status != expected_final:
        raise ValueError("final assurance status does not match per-problem assessments")
    payload = {
        "benchmark_id": report.benchmark_id, "corpus_sha256": report.corpus_sha256,
        "benchmark_report_sha256": report.benchmark_report_sha256,
        "corpus_evaluation_report_sha256": report.corpus_evaluation_report_sha256,
        "review_reproduction_report_sha256": report.review_reproduction_report_sha256,
        "problem_count": report.problem_count,
        "completed_problem_count": report.completed_problem_count,
        "blocked_problem_count": report.blocked_problem_count,
        "failed_problem_count": report.failed_problem_count,
        "safety_violation_count": report.safety_violation_count,
        "mean_stage_completion_rate": report.mean_stage_completion_rate,
        "mean_stage_evidence_coverage": report.mean_stage_evidence_coverage,
        "total_required_stage_count": report.total_required_stage_count,
        "total_passed_stage_count": report.total_passed_stage_count,
        "total_evidence_bearing_stage_count": report.total_evidence_bearing_stage_count,
        "review_ready_problem_count": report.review_ready_problem_count,
        "reproduced_problem_count": report.reproduced_problem_count,
        "challenged_problem_count": report.challenged_problem_count,
        "rejected_problem_count": report.rejected_problem_count,
        "external_review_ready_problem_count": report.external_review_ready_problem_count,
        "unresolved_issue_count": report.unresolved_issue_count,
        "summaries": [asdict(x) for x in report.summaries],
        "final_status": report.final_status, "proof_validity": "NOT_VERIFIED",
        "claim_state_mutated": False,
    }
    if report.assurance_sha256 != _digest(payload):
        raise ValueError("assurance report digest mismatch")
