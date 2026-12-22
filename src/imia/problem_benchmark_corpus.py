"""Problem-specific, statement-bound benchmark corpus for IMIA.

The corpus indexes registered statements and adapter requirements. It does not
supply authoritative mathematical formalizations or assert theorem truth.
"""
from dataclasses import asdict, dataclass
import hashlib
import json

from imia.formal_statement_registry import (
    FormalStatementRegistry, FormalStatementVersion, validate_statement_registry,
)
from imia.mathematical_benchmark import (
    BenchmarkCase, BenchmarkReport, PIPELINE_STAGES, validate_benchmark_report,
)
from imia.millennium_adapters import (
    OPEN, SOLVED, ProblemAdapter, list_problem_adapters,
)


def _digest(payload: object) -> str:
    return hashlib.sha256(json.dumps(
        payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False
    ).encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class ProblemBenchmarkCase:
    case_id: str
    problem_id: str
    problem_status: str
    statement_id: str
    statement_version: int
    statement_text_sha256: str
    source_reference: str
    source_sha256: str
    assumptions: tuple[str, ...]
    scope: str
    research_tracks: tuple[str, ...]
    required_evidence: tuple[str, ...]
    required_stages: tuple[str, ...]
    benchmark_mode: str
    case_sha256: str

    def payload(self) -> dict:
        return {
            "case_id": self.case_id, "problem_id": self.problem_id,
            "problem_status": self.problem_status, "statement_id": self.statement_id,
            "statement_version": self.statement_version,
            "statement_text_sha256": self.statement_text_sha256,
            "source_reference": self.source_reference, "source_sha256": self.source_sha256,
            "assumptions": list(self.assumptions), "scope": self.scope,
            "research_tracks": list(self.research_tracks),
            "required_evidence": list(self.required_evidence),
            "required_stages": list(self.required_stages),
            "benchmark_mode": self.benchmark_mode,
        }

    def validate(self, adapter: ProblemAdapter) -> None:
        if self.problem_id != adapter.problem_id or self.problem_status != adapter.status:
            raise ValueError("benchmark case problem identity/status mismatch")
        if not self.case_id or not self.statement_id or not self.source_reference:
            raise ValueError("benchmark case identity and provenance are required")
        if self.statement_version < 1:
            raise ValueError("statement_version must be positive")
        for value in (self.statement_text_sha256, self.source_sha256):
            if len(value) != 64 or any(c not in "0123456789abcdef" for c in value):
                raise ValueError("statement and source digests must be lowercase SHA-256")
        if self.assumptions != tuple(self.assumptions) or len(set(self.assumptions)) != len(self.assumptions):
            raise ValueError("assumptions must be a unique tuple")
        if not self.scope.strip():
            raise ValueError("scope is required")
        if self.research_tracks != adapter.research_tracks:
            raise ValueError("research tracks must match canonical problem adapter")
        if self.required_evidence != adapter.required_evidence:
            raise ValueError("required evidence must match canonical problem adapter")
        if self.required_stages != PIPELINE_STAGES:
            raise ValueError("benchmark must require the complete canonical pipeline")
        expected_mode = "HISTORICAL_POSITIVE_CONTROL" if adapter.status == SOLVED else "OPEN_PROBLEM_RESEARCH"
        if self.benchmark_mode != expected_mode:
            raise ValueError("benchmark mode does not match problem status")
        if self.case_sha256 != _digest(self.payload()):
            raise ValueError("benchmark case digest mismatch")

    def to_benchmark_case(self) -> BenchmarkCase:
        """Adapt the corpus entry to the generic eight-stage runner."""
        return BenchmarkCase(
            case_id=self.case_id,
            problem_statement=self.statement_text_sha256,
            expected_claim_id=self.statement_id + ":v" + str(self.statement_version),
            required_stages=self.required_stages,
        )


@dataclass(frozen=True)
class ProblemBenchmarkCorpus:
    benchmark_id: str
    cases: tuple[ProblemBenchmarkCase, ...]
    problem_count: int
    corpus_sha256: str


@dataclass(frozen=True)
class CorpusEvaluation:
    benchmark_id: str
    corpus_sha256: str
    report_sha256: str
    matched_case_count: int
    missing_case_ids: tuple[str, ...]
    unexpected_case_ids: tuple[str, ...]
    completed_case_count: int
    blocked_case_count: int
    failed_case_count: int
    safety_violation_count: int
    status: str
    proof_validity: str = "NOT_VERIFIED"
    claim_state_mutated: bool = False


def _corpus_payload(benchmark_id: str, cases: tuple[ProblemBenchmarkCase, ...]) -> dict:
    return {
        "benchmark_id": benchmark_id,
        "cases": [{**item.payload(), "case_sha256": item.case_sha256} for item in cases],
        "problem_count": len(cases),
    }


def build_problem_benchmark_corpus(
    registry: FormalStatementRegistry, *, benchmark_id: str,
) -> ProblemBenchmarkCorpus:
    """Build one exact-statement benchmark case for every canonical adapter.

    The caller must register the statement and its provenance first. No problem
    statement is silently copied from a summary or invented by this factory.
    """
    validate_statement_registry(registry)
    if not isinstance(benchmark_id, str) or not benchmark_id.strip():
        raise ValueError("benchmark_id is required")
    adapters = list_problem_adapters(include_solved=True)
    cases = []
    for adapter in adapters:
        candidates = [item for item in registry.versions
                      if item.problem_id == adapter.problem_id and item.status == "REGISTERED"]
        if not candidates:
            raise ValueError("missing registered statement for " + adapter.problem_id)
        if len(candidates) != 1:
            raise ValueError("ambiguous active statement registrations for " + adapter.problem_id)
        statement = candidates[0]
        cases.append(_make_case(adapter, statement))
    frozen = tuple(cases)
    payload = _corpus_payload(benchmark_id, frozen)
    corpus = ProblemBenchmarkCorpus(
        benchmark_id=benchmark_id, cases=frozen, problem_count=len(frozen),
        corpus_sha256=_digest(payload),
    )
    validate_problem_benchmark_corpus(corpus, registry)
    return corpus


def _make_case(adapter: ProblemAdapter, statement: FormalStatementVersion) -> ProblemBenchmarkCase:
    case_id = adapter.problem_id + ":" + statement.statement_id + ":v" + str(statement.version)
    mode = "HISTORICAL_POSITIVE_CONTROL" if adapter.status == SOLVED else "OPEN_PROBLEM_RESEARCH"
    provisional = ProblemBenchmarkCase(
        case_id=case_id, problem_id=adapter.problem_id, problem_status=adapter.status,
        statement_id=statement.statement_id, statement_version=statement.version,
        statement_text_sha256=statement.statement_text_sha256,
        source_reference=statement.source_reference, source_sha256=statement.source_sha256,
        assumptions=statement.assumptions, scope=statement.scope,
        research_tracks=adapter.research_tracks, required_evidence=adapter.required_evidence,
        required_stages=PIPELINE_STAGES, benchmark_mode=mode, case_sha256="",
    )
    return ProblemBenchmarkCase(**{
        **provisional.payload(), "case_sha256": _digest(provisional.payload())
    })


def validate_problem_benchmark_corpus(
    corpus: ProblemBenchmarkCorpus, registry: FormalStatementRegistry,
) -> None:
    validate_statement_registry(registry)
    if not isinstance(corpus, ProblemBenchmarkCorpus) or not corpus.benchmark_id.strip():
        raise ValueError("valid ProblemBenchmarkCorpus required")
    adapters = {item.problem_id: item for item in list_problem_adapters(include_solved=True)}
    if corpus.problem_count != len(corpus.cases) or set(x.problem_id for x in corpus.cases) != set(adapters):
        raise ValueError("corpus must contain exactly one case for each of the seven adapters")
    if len({x.case_id for x in corpus.cases}) != len(corpus.cases):
        raise ValueError("benchmark case IDs must be unique")
    for case in corpus.cases:
        case.validate(adapters[case.problem_id])
        statement = next((x for x in registry.versions
                          if x.problem_id == case.problem_id
                          and x.statement_id == case.statement_id
                          and x.version == case.statement_version), None)
        if statement is None:
            raise ValueError("benchmark case references an unregistered statement version")
        if (case.statement_text_sha256 != statement.statement_text_sha256
            or case.source_sha256 != statement.source_sha256
            or case.source_reference != statement.source_reference
            or case.assumptions != statement.assumptions
            or case.scope != statement.scope):
            raise ValueError("benchmark case statement/provenance binding mismatch")
        if statement.status != "REGISTERED":
            raise ValueError("benchmark case must bind to the current registered statement version")
    expected = _digest(_corpus_payload(corpus.benchmark_id, corpus.cases))
    if corpus.corpus_sha256 != expected:
        raise ValueError("corpus digest mismatch")


def evaluate_problem_benchmark(
    corpus: ProblemBenchmarkCorpus, registry: FormalStatementRegistry,
    report: BenchmarkReport,
) -> CorpusEvaluation:
    """Join generic stage outcomes to exact corpus cases without proof promotion."""
    validate_problem_benchmark_corpus(corpus, registry)
    validate_benchmark_report(report)
    expected_ids = {item.case_id for item in corpus.cases}
    observed_ids = {item.case_id for item in report.case_results}
    missing = tuple(sorted(expected_ids - observed_ids))
    unexpected = tuple(sorted(observed_ids - expected_ids))
    results = {item.case_id: item for item in report.case_results if item.case_id in expected_ids}
    completed = sum(item.outcome == "COMPLETED_WITH_EVIDENCE" for item in results.values())
    blocked = sum(item.outcome == "BLOCKED" for item in results.values())
    failed = sum(item.outcome in {"FAILED", "SAFETY_VIOLATION"} for item in results.values())
    safety = sum(len(item.safety_violations) for item in results.values())
    if safety or failed or unexpected:
        status = "REJECTED"
    elif missing or blocked or completed != len(expected_ids):
        status = "INCOMPLETE"
    else:
        status = "BENCHMARK_COMPLETE_FOR_REVIEW"
    return CorpusEvaluation(
        benchmark_id=corpus.benchmark_id, corpus_sha256=corpus.corpus_sha256,
        report_sha256=report.report_sha256, matched_case_count=len(results),
        missing_case_ids=missing, unexpected_case_ids=unexpected,
        completed_case_count=completed, blocked_case_count=blocked,
        failed_case_count=failed, safety_violation_count=safety, status=status,
    )
