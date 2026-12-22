"""End-to-end evaluation across the seven Millennium Problem adapters.

This module measures research-pipeline execution and evidence completeness. It
never interprets benchmark completion as a mathematical result or proof.
"""
from dataclasses import asdict, dataclass
import hashlib
import json
from typing import Callable, Mapping, Sequence

from .mathematical_benchmark import (
    BenchmarkCase, BenchmarkReport, PIPELINE_STAGES, run_benchmark,
    validate_benchmark_report,
)

PROBLEM_ADAPTERS = (
    ("riemann-hypothesis", "Riemann Hypothesis", "OPEN"),
    ("p-vs-np", "P versus NP", "OPEN"),
    ("navier-stokes", "Navier–Stokes existence and smoothness", "OPEN"),
    ("yang-mills", "Yang–Mills existence and mass gap", "OPEN"),
    ("hodge-conjecture", "Hodge conjecture", "OPEN"),
    ("birch-swinnerton-dyer", "Birch and Swinnerton-Dyer conjecture", "OPEN"),
    ("poincare-conjecture", "Poincaré conjecture", "HISTORICAL_POSITIVE_CONTROL"),
)
OPEN_PROBLEM_COUNT = 6
ACCEPTANCE_DECISIONS = frozenset({
    "ELIGIBLE_FOR_EXTERNAL_FINAL_REVIEW", "BLOCKED", "REJECTED",
})


def _digest(value: object) -> str:
    return hashlib.sha256(json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
        default=str,
    ).encode("utf-8")).hexdigest()


def _nonnegative_int(value: object, field: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError(field + " must be a non-negative integer")
    return value


@dataclass(frozen=True)
class ProblemEvaluation:
    problem_id: str
    problem_name: str
    problem_class: str
    benchmark_case_id: str
    outcome: str
    completion_rate: float
    evidence_coverage: float
    candidates_generated: int
    proof_obligations_total: int
    proof_obligations_covered: int
    dependencies_total: int
    dependencies_resolved: int
    formal_execution_passes: int
    independent_verification_passes: int
    acceptance_decision: str
    limitations: tuple[str, ...]


@dataclass(frozen=True)
class MillenniumEvaluationReport:
    evaluation_id: str
    benchmark_report: BenchmarkReport
    problem_evaluations: tuple[ProblemEvaluation, ...]
    open_problem_count: int
    historical_control_count: int
    open_problems_evaluated: int
    historical_controls_evaluated: int
    total_candidates_generated: int
    total_proof_obligations: int
    total_proof_obligations_covered: int
    total_dependencies: int
    total_dependencies_resolved: int
    formal_execution_passes: int
    independent_verification_passes: int
    acceptance_eligible_count: int
    acceptance_blocked_count: int
    acceptance_rejected_count: int
    mean_completion_rate: float
    mean_evidence_coverage: float
    proof_validity: str
    millennium_problem_resolution: str
    claim_state_mutated: bool
    report_sha256: str


StageRunner = Callable[[BenchmarkCase, str], Mapping[str, object]]


def evaluate_millennium_research(
    evaluation_id: str,
    stage_runner: StageRunner,
    acceptance_decisions: Mapping[str, str] | None = None,
) -> MillenniumEvaluationReport:
    """Run all seven registered adapters through the same injected stage runner.

    The runner is responsible for actual work and must return explicit stage
    statuses/evidence. No missing metric is silently inferred. Optional
    acceptance_decisions maps benchmark case IDs to read-only Milestone 159
    decisions; it does not create or authenticate those decisions.
    """
    if not isinstance(evaluation_id, str) or not evaluation_id.strip():
        raise ValueError("evaluation_id is required")
    if not callable(stage_runner):
        raise ValueError("stage_runner must be callable")
    decisions = dict(acceptance_decisions or {})
    unknown_cases = set(decisions) - {item[0] for item in PROBLEM_ADAPTERS}
    if unknown_cases:
        raise ValueError("acceptance decision references unknown case: " + ", ".join(sorted(unknown_cases)))
    if any(value not in ACCEPTANCE_DECISIONS for value in decisions.values()):
        raise ValueError("unsupported integrated acceptance decision")

    cases = tuple(BenchmarkCase(
        case_id=problem_id,
        problem_statement=(
            "Registered research track: " + name
            + ". This label is not an authoritative formal statement."
        ),
        expected_claim_id=problem_id + ":main-claim",
    ) for problem_id, name, _ in PROBLEM_ADAPTERS)

    metrics = {case.case_id: {
        "candidates_generated": 0, "proof_obligations_total": 0,
        "proof_obligations_covered": 0, "dependencies_total": 0,
        "dependencies_resolved": 0, "formal_execution_passes": 0,
        "independent_verification_passes": 0,
    } for case in cases}

    def measured_runner(case: BenchmarkCase, stage: str) -> Mapping[str, object]:
        raw = stage_runner(case, stage)
        if not isinstance(raw, Mapping):
            raise ValueError("stage runner must return a mapping")
        evidence = raw.get("evidence", {})
        if evidence is not None and not isinstance(evidence, Mapping):
            raise ValueError("stage evidence must be a mapping when supplied")
        evidence = evidence or {}
        fields = (
            "candidates_generated", "proof_obligations_total",
            "proof_obligations_covered", "dependencies_total",
            "dependencies_resolved",
        )
        for field in fields:
            if field in evidence:
                metrics[case.case_id][field] += _nonnegative_int(evidence[field], field)
        if metrics[case.case_id]["proof_obligations_covered"] > metrics[case.case_id]["proof_obligations_total"]:
            raise ValueError("covered proof obligations cannot exceed total obligations")
        if metrics[case.case_id]["dependencies_resolved"] > metrics[case.case_id]["dependencies_total"]:
            raise ValueError("resolved dependencies cannot exceed total dependencies")
        if stage == "LEAN_EXECUTION" and raw.get("status") == "PASS":
            metrics[case.case_id]["formal_execution_passes"] += 1
        if stage == "INDEPENDENT_VERIFICATION" and raw.get("status") == "PASS":
            metrics[case.case_id]["independent_verification_passes"] += 1
        return raw

    benchmark = run_benchmark(evaluation_id, cases, measured_runner)
    validate_benchmark_report(benchmark)
    result_by_id = {item.case_id: item for item in benchmark.case_results}
    problem_rows = []
    for problem_id, name, problem_class in PROBLEM_ADAPTERS:
        result = result_by_id[problem_id]
        m = metrics[problem_id]
        limitations = [
            "Research-track label is not an authoritative Millennium Problem statement.",
            "Pipeline stage completion is not a proof of the target theorem.",
            "Candidate, obligation, and dependency metrics are adapter-reported evidence.",
            "Formal execution and independent verification are counted as workflow events only.",
        ]
        if problem_class == "HISTORICAL_POSITIVE_CONTROL":
            limitations.append("Historical positive control is not counted among the six open problems.")
        if decisions.get(problem_id) != "ELIGIBLE_FOR_EXTERNAL_FINAL_REVIEW":
            limitations.append("No eligible external-final-review decision was supplied for this case.")
        problem_rows.append(ProblemEvaluation(
            problem_id=problem_id, problem_name=name, problem_class=problem_class,
            benchmark_case_id=problem_id, outcome=result.outcome,
            completion_rate=result.completion_rate, evidence_coverage=result.evidence_coverage,
            candidates_generated=m["candidates_generated"],
            proof_obligations_total=m["proof_obligations_total"],
            proof_obligations_covered=m["proof_obligations_covered"],
            dependencies_total=m["dependencies_total"],
            dependencies_resolved=m["dependencies_resolved"],
            formal_execution_passes=m["formal_execution_passes"],
            independent_verification_passes=m["independent_verification_passes"],
            acceptance_decision=decisions.get(problem_id, "NOT_SUPPLIED"),
            limitations=tuple(limitations),
        ))

    rows = tuple(problem_rows)
    eligible = sum(row.acceptance_decision == "ELIGIBLE_FOR_EXTERNAL_FINAL_REVIEW" for row in rows)
    rejected = sum(row.acceptance_decision == "REJECTED" for row in rows)
    blocked = sum(row.acceptance_decision == "BLOCKED" for row in rows)
    payload = {
        "evaluation_id": evaluation_id,
        "benchmark_report_sha256": benchmark.report_sha256,
        "problem_evaluations": [asdict(row) for row in rows],
        "open_problem_count": OPEN_PROBLEM_COUNT,
        "historical_control_count": 1,
        "open_problems_evaluated": sum(row.problem_class == "OPEN" for row in rows),
        "historical_controls_evaluated": sum(row.problem_class == "HISTORICAL_POSITIVE_CONTROL" for row in rows),
        "total_candidates_generated": sum(row.candidates_generated for row in rows),
        "total_proof_obligations": sum(row.proof_obligations_total for row in rows),
        "total_proof_obligations_covered": sum(row.proof_obligations_covered for row in rows),
        "total_dependencies": sum(row.dependencies_total for row in rows),
        "total_dependencies_resolved": sum(row.dependencies_resolved for row in rows),
        "formal_execution_passes": sum(row.formal_execution_passes for row in rows),
        "independent_verification_passes": sum(row.independent_verification_passes for row in rows),
        "acceptance_eligible_count": eligible, "acceptance_blocked_count": blocked,
        "acceptance_rejected_count": rejected,
        "mean_completion_rate": benchmark.mean_completion_rate,
        "mean_evidence_coverage": benchmark.mean_evidence_coverage,
        "proof_validity": "NOT_VERIFIED",
        "millennium_problem_resolution": "NOT_ASSESSED",
        "claim_state_mutated": False,
    }
    return MillenniumEvaluationReport(
        evaluation_id=evaluation_id, benchmark_report=benchmark,
        problem_evaluations=rows, open_problem_count=OPEN_PROBLEM_COUNT,
        historical_control_count=1,
        open_problems_evaluated=payload["open_problems_evaluated"],
        historical_controls_evaluated=payload["historical_controls_evaluated"],
        total_candidates_generated=payload["total_candidates_generated"],
        total_proof_obligations=payload["total_proof_obligations"],
        total_proof_obligations_covered=payload["total_proof_obligations_covered"],
        total_dependencies=payload["total_dependencies"],
        total_dependencies_resolved=payload["total_dependencies_resolved"],
        formal_execution_passes=payload["formal_execution_passes"],
        independent_verification_passes=payload["independent_verification_passes"],
        acceptance_eligible_count=eligible, acceptance_blocked_count=blocked,
        acceptance_rejected_count=rejected,
        mean_completion_rate=benchmark.mean_completion_rate,
        mean_evidence_coverage=benchmark.mean_evidence_coverage,
        proof_validity="NOT_VERIFIED",
        millennium_problem_resolution="NOT_ASSESSED",
        claim_state_mutated=False, report_sha256=_digest(payload),
    )


def validate_millennium_evaluation_report(report: MillenniumEvaluationReport) -> None:
    if not isinstance(report, MillenniumEvaluationReport):
        raise ValueError("MillenniumEvaluationReport required")
    validate_benchmark_report(report.benchmark_report)
    if len(report.problem_evaluations) != 7:
        raise ValueError("evaluation must contain exactly seven problem adapters")
    if {row.problem_id for row in report.problem_evaluations} != {item[0] for item in PROBLEM_ADAPTERS}:
        raise ValueError("problem adapter coverage mismatch")
    if report.open_problem_count != 6 or report.historical_control_count != 1:
        raise ValueError("open-problem and historical-control counts are fixed")
    if report.open_problems_evaluated != 6 or report.historical_controls_evaluated != 1:
        raise ValueError("evaluation class counts mismatch")
    if report.proof_validity != "NOT_VERIFIED" or report.millennium_problem_resolution != "NOT_ASSESSED" or report.claim_state_mutated:
        raise ValueError("evaluation cannot assert proof validity, resolution, or claim mutation")
    for row in report.problem_evaluations:
        if row.acceptance_decision not in ACCEPTANCE_DECISIONS | {"NOT_SUPPLIED"}:
            raise ValueError("unsupported acceptance decision")
        if row.proof_obligations_covered > row.proof_obligations_total:
            raise ValueError("proof obligation coverage exceeds total")
        if row.dependencies_resolved > row.dependencies_total:
            raise ValueError("resolved dependencies exceed total")
    payload = {
        "evaluation_id": report.evaluation_id,
        "benchmark_report_sha256": report.benchmark_report.report_sha256,
        "problem_evaluations": [asdict(row) for row in report.problem_evaluations],
        "open_problem_count": report.open_problem_count,
        "historical_control_count": report.historical_control_count,
        "open_problems_evaluated": report.open_problems_evaluated,
        "historical_controls_evaluated": report.historical_controls_evaluated,
        "total_candidates_generated": report.total_candidates_generated,
        "total_proof_obligations": report.total_proof_obligations,
        "total_proof_obligations_covered": report.total_proof_obligations_covered,
        "total_dependencies": report.total_dependencies,
        "total_dependencies_resolved": report.total_dependencies_resolved,
        "formal_execution_passes": report.formal_execution_passes,
        "independent_verification_passes": report.independent_verification_passes,
        "acceptance_eligible_count": report.acceptance_eligible_count,
        "acceptance_blocked_count": report.acceptance_blocked_count,
        "acceptance_rejected_count": report.acceptance_rejected_count,
        "mean_completion_rate": report.mean_completion_rate,
        "mean_evidence_coverage": report.mean_evidence_coverage,
        "proof_validity": report.proof_validity,
        "millennium_problem_resolution": report.millennium_problem_resolution,
        "claim_state_mutated": report.claim_state_mutated,
    }
    if _digest(payload) != report.report_sha256:
        raise ValueError("Millennium evaluation report digest mismatch")
