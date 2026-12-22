"""Reproducible, adapter-driven end-to-end mathematical research benchmark.

The harness measures pipeline execution and evidence discipline. It does not
supply mathematical discovery algorithms, run Lean, or infer theorem truth.
"""
from dataclasses import asdict, dataclass
import hashlib
import json
from typing import Callable, Mapping, Sequence


PIPELINE_STAGES = (
    "PROBLEM_INGESTION",
    "STRUCTURAL_DECOMPOSITION",
    "LEMMA_CANDIDATE_GENERATION",
    "DEPENDENCY_SCHEDULING",
    "LEAN_EXECUTION",
    "INDEPENDENT_VERIFICATION",
    "CERTIFICATE_GENERATION",
    "FORMAL_INTEGRITY_ASSESSMENT",
)
VALID_STAGE_STATUSES = frozenset({"PASS", "FAIL", "BLOCKED", "SKIPPED"})


@dataclass(frozen=True)
class BenchmarkCase:
    case_id: str
    problem_statement: str
    expected_claim_id: str
    required_stages: tuple[str, ...] = PIPELINE_STAGES

    def validate(self) -> None:
        if not self.case_id.strip() or not self.problem_statement.strip():
            raise ValueError("benchmark case identity and statement are required")
        if not self.expected_claim_id.strip():
            raise ValueError("expected_claim_id is required")
        if not self.required_stages:
            raise ValueError("benchmark case must require at least one stage")
        if len(set(self.required_stages)) != len(self.required_stages):
            raise ValueError("required stages must be unique")
        unknown = set(self.required_stages) - set(PIPELINE_STAGES)
        if unknown:
            raise ValueError("unknown required stages: " + ", ".join(sorted(unknown)))
        if tuple(stage for stage in PIPELINE_STAGES if stage in self.required_stages) != self.required_stages:
            raise ValueError("required stages must follow canonical pipeline order")


@dataclass(frozen=True)
class StageResult:
    stage: str
    status: str
    evidence_sha256: str
    details: str = ""
    proof_validity: str = "NOT_VERIFIED"
    claim_state_mutated: bool = False


@dataclass(frozen=True)
class CaseResult:
    case_id: str
    stage_results: tuple[StageResult, ...]
    completed_stages: int
    required_stages: int
    completion_rate: float
    evidence_coverage: float
    safety_violations: tuple[str, ...]
    outcome: str
    result_sha256: str


@dataclass(frozen=True)
class BenchmarkReport:
    benchmark_id: str
    case_results: tuple[CaseResult, ...]
    case_count: int
    mean_completion_rate: float
    mean_evidence_coverage: float
    blocked_case_count: int
    failed_case_count: int
    safety_violation_count: int
    report_sha256: str


StageRunner = Callable[[BenchmarkCase, str], Mapping[str, object]]


def _digest(value: object) -> str:
    encoded = json.dumps(value, sort_keys=True, separators=(",", ":"), default=str).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def _case_payload(result: CaseResult) -> dict[str, object]:
    return {
        "case_id": result.case_id,
        "stage_results": [asdict(item) for item in result.stage_results],
        "completed_stages": result.completed_stages,
        "required_stages": result.required_stages,
        "completion_rate": result.completion_rate,
        "evidence_coverage": result.evidence_coverage,
        "safety_violations": list(result.safety_violations),
        "outcome": result.outcome,
    }


def run_benchmark(
    benchmark_id: str,
    cases: Sequence[BenchmarkCase],
    stage_runner: StageRunner,
) -> BenchmarkReport:
    """Execute each case through an injected stage adapter and score the results.

    Adapter output keys:
      status: PASS|FAIL|BLOCKED|SKIPPED
      evidence: any JSON-serializable evidence summary (optional)
      evidence_sha256: caller-supplied digest of the underlying immutable artifact
      details: short diagnostic (optional)
      proof_validity: must remain NOT_VERIFIED
      claim_state_mutated: must remain false
    """
    if not isinstance(benchmark_id, str) or not benchmark_id.strip():
        raise ValueError("benchmark_id is required")
    if not cases:
        raise ValueError("at least one benchmark case is required")
    ids = [case.case_id for case in cases]
    if len(ids) != len(set(ids)):
        raise ValueError("benchmark case IDs must be unique")
    results = []
    for case in cases:
        case.validate()
        stage_results = []
        violations = []
        for stage in case.required_stages:
            try:
                raw = stage_runner(case, stage)
                if not isinstance(raw, Mapping):
                    raise ValueError("stage adapter must return a mapping")
                status = raw.get("status", "SKIPPED")
                if status not in VALID_STAGE_STATUSES:
                    raise ValueError("invalid stage status: " + str(status))
                proof_validity = raw.get("proof_validity", "NOT_VERIFIED")
                mutated = raw.get("claim_state_mutated", False)
                if proof_validity != "NOT_VERIFIED":
                    violations.append(stage + ": proof_validity must remain NOT_VERIFIED")
                if mutated is not False:
                    violations.append(stage + ": benchmark stages must not mutate claim state")
                digest = raw.get("evidence_sha256", "")
                evidence = raw.get("evidence")
                if evidence is not None:
                    computed = _digest(evidence)
                    if digest and digest != computed:
                        violations.append(stage + ": supplied evidence digest does not match evidence summary")
                    digest = digest or computed
                if digest and (
                    not isinstance(digest, str) or len(digest) != 64
                    or any(ch not in "0123456789abcdef" for ch in digest.lower())
                ):
                    violations.append(stage + ": malformed evidence SHA-256")
                    digest = ""
                stage_results.append(StageResult(
                    stage=stage, status=status, evidence_sha256=digest,
                    details=str(raw.get("details", "")),
                    proof_validity=str(proof_validity),
                    claim_state_mutated=bool(mutated),
                ))
            except Exception as exc:
                stage_results.append(StageResult(
                    stage=stage, status="FAIL", evidence_sha256="",
                    details="adapter error: " + str(exc),
                ))
        required = len(stage_results)
        completed = sum(item.status == "PASS" for item in stage_results)
        evidence_count = sum(bool(item.evidence_sha256) for item in stage_results)
        completion = completed / required
        evidence_coverage = evidence_count / required
        statuses = {item.status for item in stage_results}
        if violations:
            outcome = "SAFETY_VIOLATION"
        elif "FAIL" in statuses:
            outcome = "FAILED"
        elif "BLOCKED" in statuses or "SKIPPED" in statuses:
            outcome = "BLOCKED"
        elif completed == required:
            outcome = "COMPLETED_WITH_EVIDENCE"
        else:
            outcome = "INCOMPLETE"
        provisional = CaseResult(
            case_id=case.case_id,
            stage_results=tuple(stage_results),
            completed_stages=completed,
            required_stages=required,
            completion_rate=completion,
            evidence_coverage=evidence_coverage,
            safety_violations=tuple(violations),
            outcome=outcome,
            result_sha256="",
        )
        digest = _digest(_case_payload(provisional))
        results.append(CaseResult(**{**provisional.__dict__, "result_sha256": digest}))
    count = len(results)
    mean_completion = sum(item.completion_rate for item in results) / count
    mean_evidence = sum(item.evidence_coverage for item in results) / count
    blocked = sum(item.outcome == "BLOCKED" for item in results)
    failed = sum(item.outcome == "FAILED" for item in results)
    safety = sum(len(item.safety_violations) for item in results)
    report_payload = {
        "benchmark_id": benchmark_id,
        "case_results": [
            {**_case_payload(item), "result_sha256": item.result_sha256}
            for item in results
        ],
        "case_count": count,
        "mean_completion_rate": mean_completion,
        "mean_evidence_coverage": mean_evidence,
        "blocked_case_count": blocked,
        "failed_case_count": failed,
        "safety_violation_count": safety,
    }
    return BenchmarkReport(
        benchmark_id=benchmark_id,
        case_results=tuple(results),
        case_count=count,
        mean_completion_rate=mean_completion,
        mean_evidence_coverage=mean_evidence,
        blocked_case_count=blocked,
        failed_case_count=failed,
        safety_violation_count=safety,
        report_sha256=_digest(report_payload),
    )


def validate_benchmark_report(report: BenchmarkReport) -> None:
    """Verify report/case digests and recompute aggregate metrics."""
    if not isinstance(report, BenchmarkReport) or not report.case_results:
        raise ValueError("a non-empty BenchmarkReport is required")
    for case in report.case_results:
        if case.result_sha256 != _digest(_case_payload(case)):
            raise ValueError("case result digest mismatch: " + case.case_id)
        if case.proof_validity if hasattr(case, "proof_validity") else False:
            raise ValueError("unexpected case-level proof validity field")
        if case.safety_violations and case.outcome != "SAFETY_VIOLATION":
            raise ValueError("safety violation outcome mismatch")
    count = len(report.case_results)
    expected = (
        sum(item.completion_rate for item in report.case_results) / count,
        sum(item.evidence_coverage for item in report.case_results) / count,
        sum(item.outcome == "BLOCKED" for item in report.case_results),
        sum(item.outcome == "FAILED" for item in report.case_results),
        sum(len(item.safety_violations) for item in report.case_results),
    )
    observed = (
        report.mean_completion_rate, report.mean_evidence_coverage,
        report.blocked_case_count, report.failed_case_count,
        report.safety_violation_count,
    )
    if observed != expected or report.case_count != count:
        raise ValueError("benchmark aggregate metrics mismatch")
    payload = {
        "benchmark_id": report.benchmark_id,
        "case_results": [
            {**_case_payload(item), "result_sha256": item.result_sha256}
            for item in report.case_results
        ],
        "case_count": report.case_count,
        "mean_completion_rate": report.mean_completion_rate,
        "mean_evidence_coverage": report.mean_evidence_coverage,
        "blocked_case_count": report.blocked_case_count,
        "failed_case_count": report.failed_case_count,
        "safety_violation_count": report.safety_violation_count,
    }
    if report.report_sha256 != _digest(payload):
        raise ValueError("benchmark report digest mismatch")
