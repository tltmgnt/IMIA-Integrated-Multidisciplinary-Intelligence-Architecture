"""Statement-bound independent review and reproduction assessment for IMIA.

All reviewer, candidate, runner, and environment identities are caller-supplied.
This module checks consistency and provenance bindings; it does not authenticate
people or execute mathematical proofs or reproduction runs.
"""
from dataclasses import asdict, dataclass
import hashlib
import json
from typing import Iterable

from .problem_benchmark_corpus import (
    CorpusEvaluation, ProblemBenchmarkCorpus, evaluate_problem_benchmark,
    validate_problem_benchmark_corpus,
)
from .formal_statement_registry import FormalStatementRegistry
from .mathematical_benchmark import BenchmarkReport, validate_benchmark_report
from .reproduction_audit import (
    ReproductionRun, audit_reproductions, validate_reproduction_report,
)

REVIEW_DECISIONS = frozenset({"SUPPORT", "CHALLENGE", "INCONCLUSIVE", "REJECT"})


def _canonical(value: object) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, default=str).encode("utf-8")


def _digest(value: object) -> str:
    return hashlib.sha256(_canonical(value)).hexdigest()


def _valid_digest(value: str) -> bool:
    return (isinstance(value, str) and len(value) == 64
            and all(ch in "0123456789abcdef" for ch in value))


@dataclass(frozen=True)
class CandidateCaseBinding:
    """Caller-registered identity for a candidate assessed against one corpus case."""
    case_id: str
    candidate_id: str
    benchmark_result_sha256: str
    formal_source_sha256: str
    evidence_sha256: str

    def validate(self) -> None:
        for name in ("case_id", "candidate_id"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(name + " is required")
        for name in ("benchmark_result_sha256", "formal_source_sha256", "evidence_sha256"):
            if not _valid_digest(getattr(self, name)):
                raise ValueError(name + " must be a lowercase SHA-256 digest")


@dataclass(frozen=True)
class IndependentCaseReview:
    review_id: str
    case_id: str
    statement_id: str
    statement_version: int
    statement_text_sha256: str
    source_sha256: str
    candidate_id: str
    benchmark_result_sha256: str
    evidence_sha256: str
    reviewer_id: str
    organization: str
    decision: str
    review_scope: str
    rationale: str
    review_sha256: str

    def payload(self) -> dict:
        return {key: value for key, value in asdict(self).items()
                if key != "review_sha256"}

    def validate(self) -> None:
        for name in ("review_id", "case_id", "statement_id", "candidate_id",
                     "reviewer_id", "organization", "review_scope", "rationale"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(name + " is required")
        if isinstance(self.statement_version, bool) or not isinstance(self.statement_version, int) or self.statement_version < 1:
            raise ValueError("statement_version must be positive")
        for name in ("statement_text_sha256", "source_sha256",
                     "benchmark_result_sha256", "evidence_sha256", "review_sha256"):
            if not _valid_digest(getattr(self, name)):
                raise ValueError(name + " must be a lowercase SHA-256 digest")
        if self.decision not in REVIEW_DECISIONS:
            raise ValueError("unsupported review decision")
        if self.review_sha256 != _digest(self.payload()):
            raise ValueError("review digest mismatch")


def create_independent_case_review(
    *, review_id: str, case_id: str, statement_id: str,
    statement_version: int, statement_text_sha256: str, source_sha256: str,
    candidate_id: str, benchmark_result_sha256: str, evidence_sha256: str,
    reviewer_id: str, organization: str, decision: str,
    review_scope: str, rationale: str,
) -> IndependentCaseReview:
    item = IndependentCaseReview(
        review_id=review_id, case_id=case_id, statement_id=statement_id,
        statement_version=statement_version,
        statement_text_sha256=statement_text_sha256, source_sha256=source_sha256,
        candidate_id=candidate_id, benchmark_result_sha256=benchmark_result_sha256,
        evidence_sha256=evidence_sha256, reviewer_id=reviewer_id,
        organization=organization, decision=decision, review_scope=review_scope,
        rationale=rationale, review_sha256="",
    )
    result = IndependentCaseReview(**{**asdict(item), "review_sha256": _digest(item.payload())})
    result.validate()
    return result


@dataclass(frozen=True)
class CaseReproductionAttestation:
    """Binds an existing reproduction run to the exact case/candidate/evidence."""
    run: ReproductionRun
    statement_id: str
    statement_version: int
    statement_text_sha256: str
    source_sha256: str
    candidate_id: str
    benchmark_result_sha256: str
    evidence_sha256: str
    attestation_sha256: str

    def payload(self) -> dict:
        return {
            "run": asdict(self.run), "statement_id": self.statement_id,
            "statement_version": self.statement_version,
            "statement_text_sha256": self.statement_text_sha256,
            "source_sha256": self.source_sha256, "candidate_id": self.candidate_id,
            "benchmark_result_sha256": self.benchmark_result_sha256,
            "evidence_sha256": self.evidence_sha256,
        }

    def validate(self) -> None:
        self.run.validate()
        for name in ("statement_id", "candidate_id"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(name + " is required")
        if isinstance(self.statement_version, bool) or not isinstance(self.statement_version, int) or self.statement_version < 1:
            raise ValueError("statement_version must be positive")
        for name in ("statement_text_sha256", "source_sha256",
                     "benchmark_result_sha256", "evidence_sha256",
                     "attestation_sha256"):
            if not _valid_digest(getattr(self, name)):
                raise ValueError(name + " must be a lowercase SHA-256 digest")
        if self.run.case_id == "":
            raise ValueError("reproduction run case_id is required")
        if self.run.result_sha256 != self.benchmark_result_sha256:
            raise ValueError("reproduction result digest must match the benchmark result")
        if self.run.evidence_sha256 != self.evidence_sha256:
            raise ValueError("reproduction evidence digest must match candidate evidence")
        if self.attestation_sha256 != _digest(self.payload()):
            raise ValueError("reproduction attestation digest mismatch")


def create_case_reproduction_attestation(
    *, run: ReproductionRun, statement_id: str, statement_version: int,
    statement_text_sha256: str, source_sha256: str, candidate_id: str,
    benchmark_result_sha256: str, evidence_sha256: str,
) -> CaseReproductionAttestation:
    item = CaseReproductionAttestation(
        run=run, statement_id=statement_id, statement_version=statement_version,
        statement_text_sha256=statement_text_sha256, source_sha256=source_sha256,
        candidate_id=candidate_id, benchmark_result_sha256=benchmark_result_sha256,
        evidence_sha256=evidence_sha256, attestation_sha256="",
    )
    result = CaseReproductionAttestation(
        **{**item.__dict__, "attestation_sha256": _digest(item.payload())}
    )
    result.validate()
    return result


@dataclass(frozen=True)
class CaseReviewReproductionAssessment:
    case_id: str
    statement_id: str
    statement_version: int
    candidate_id: str
    benchmark_result_sha256: str
    evidence_sha256: str
    review_status: str
    reproduction_status: str
    reviewer_count: int
    supporting_reviewers: tuple[str, ...]
    challenging_reviewers: tuple[str, ...]
    inconclusive_reviewers: tuple[str, ...]
    rejecting_reviewers: tuple[str, ...]
    reproduction_run_ids: tuple[str, ...]
    independent_environment_count: int
    matching_reproduction_count: int
    unresolved_issues: tuple[str, ...]
    assessment_sha256: str
    proof_validity: str = "NOT_VERIFIED"
    claim_state_mutated: bool = False


@dataclass(frozen=True)
class IndependentReviewReproductionReport:
    benchmark_id: str
    corpus_sha256: str
    benchmark_report_sha256: str
    corpus_evaluation_status: str
    assessments: tuple[CaseReviewReproductionAssessment, ...]
    case_count: int
    review_ready_case_count: int
    reproduced_case_count: int
    blocked_case_count: int
    challenged_case_count: int
    rejected_case_count: int
    report_sha256: str
    proof_validity: str = "NOT_VERIFIED"
    claim_state_mutated: bool = False


def assess_independent_reviews_and_reproduction(
    corpus: ProblemBenchmarkCorpus,
    registry: FormalStatementRegistry,
    benchmark_report: BenchmarkReport,
    corpus_evaluation: CorpusEvaluation,
    candidate_bindings: Iterable[CandidateCaseBinding],
    reviews: Iterable[IndependentCaseReview],
    reproductions: Iterable[CaseReproductionAttestation],
    *,
    minimum_independent_reviewers: int = 2,
    minimum_independent_environments: int = 2,
) -> IndependentReviewReproductionReport:
    """Produce a read-only per-case review/reproduction assessment.

    A case is REVIEW_READY only when it has at least the configured number of
    SUPPORT reviews from distinct reviewer IDs and organizations, no challenge,
    inconclusive, or reject, and the exact benchmark/evidence bindings match.
    REPRODUCED additionally requires independent runs to match exact outputs.
    """
    validate_problem_benchmark_corpus(corpus, registry)
    validate_benchmark_report(benchmark_report)
    expected_evaluation = evaluate_problem_benchmark(corpus, registry, benchmark_report)
    if corpus_evaluation != expected_evaluation:
        raise ValueError("corpus evaluation does not match the supplied benchmark report")
    for name, value in (("minimum_independent_reviewers", minimum_independent_reviewers),
                        ("minimum_independent_environments", minimum_independent_environments)):
        if isinstance(value, bool) or not isinstance(value, int) or value < 2:
            raise ValueError(name + " must be at least 2")

    cases = {item.case_id: item for item in corpus.cases}
    benchmark_results = {item.case_id: item for item in benchmark_report.case_results}
    bindings = tuple(candidate_bindings)
    if len({item.case_id for item in bindings}) != len(bindings):
        raise ValueError("exactly one candidate binding is allowed per case")
    binding_by_case = {}
    for item in bindings:
        if not isinstance(item, CandidateCaseBinding):
            raise ValueError("candidate_bindings must contain CandidateCaseBinding")
        item.validate()
        if item.case_id not in cases:
            raise ValueError("candidate binding references unknown corpus case")
        result = benchmark_results.get(item.case_id)
        if result is None or item.benchmark_result_sha256 != result.result_sha256:
            raise ValueError("candidate binding does not match exact benchmark result")
        binding_by_case[item.case_id] = item

    review_items = tuple(reviews)
    run_items = tuple(reproductions)
    for item in review_items:
        if not isinstance(item, IndependentCaseReview):
            raise ValueError("reviews must contain IndependentCaseReview")
        item.validate()
    if len({item.review_id for item in review_items}) != len(review_items):
        raise ValueError("review IDs must be unique")
    if any(item.case_id not in cases for item in review_items):
        raise ValueError("review references an unknown corpus case")
    reviewer_case_pairs = [(item.case_id, item.reviewer_id) for item in review_items]
    if len(set(reviewer_case_pairs)) != len(reviewer_case_pairs):
        raise ValueError("reviewer IDs must be unique within each case")
    for item in run_items:
        if not isinstance(item, CaseReproductionAttestation):
            raise ValueError("reproductions must contain CaseReproductionAttestation")
        item.validate()
    if len({item.run.run_id for item in run_items}) != len(run_items):
        raise ValueError("reproduction run IDs must be globally unique")
    if any(item.run.case_id not in cases for item in run_items):
        raise ValueError("reproduction references an unknown corpus case")

    assessments = []
    for case_id, case in sorted(cases.items()):
        binding = binding_by_case.get(case_id)
        result = benchmark_results.get(case_id)
        issues = []
        if binding is None:
            issues.append("No candidate-specific binding was supplied.")
            candidate_id = ""
            result_digest = result.result_sha256 if result else ""
            evidence_digest = ""
        else:
            candidate_id = binding.candidate_id
            result_digest = binding.benchmark_result_sha256
            evidence_digest = binding.evidence_sha256

        matched_reviews = []
        for review in review_items:
            if review.case_id != case_id:
                continue
            exact = (
                binding is not None
                and review.statement_id == case.statement_id
                and review.statement_version == case.statement_version
                and review.statement_text_sha256 == case.statement_text_sha256
                and review.source_sha256 == case.source_sha256
                and review.candidate_id == candidate_id
                and review.benchmark_result_sha256 == result_digest
                and review.evidence_sha256 == evidence_digest
            )
            if exact:
                matched_reviews.append(review)
            else:
                issues.append("Review " + review.review_id + " is stale or mismatched and was excluded.")

        support = tuple(sorted(x.reviewer_id for x in matched_reviews if x.decision == "SUPPORT"))
        challenge = tuple(sorted(x.reviewer_id for x in matched_reviews if x.decision == "CHALLENGE"))
        inconclusive = tuple(sorted(x.reviewer_id for x in matched_reviews if x.decision == "INCONCLUSIVE"))
        rejected = tuple(sorted(x.reviewer_id for x in matched_reviews if x.decision == "REJECT"))
        support_orgs = {x.organization for x in matched_reviews if x.decision == "SUPPORT"}
        if rejected:
            review_status = "REJECTED"
        elif challenge:
            review_status = "CHALLENGED"
            issues.append("A matching independent review challenged the candidate evidence.")
        elif inconclusive:
            review_status = "INCONCLUSIVE"
            issues.append("A matching independent review is inconclusive.")
        elif len(support) >= minimum_independent_reviewers and len(support_orgs) >= minimum_independent_reviewers:
            review_status = "REVIEW_READY"
        else:
            review_status = "INSUFFICIENT_INDEPENDENT_REVIEW"
            issues.append("Insufficient distinct supporting reviewers and organizations.")

        matching_runs = []
        for attestation in run_items:
            if attestation.run.case_id != case_id:
                continue
            exact = (
                binding is not None
                and attestation.statement_id == case.statement_id
                and attestation.statement_version == case.statement_version
                and attestation.statement_text_sha256 == case.statement_text_sha256
                and attestation.source_sha256 == case.source_sha256
                and attestation.run.fingerprint.source_sha256 == binding.formal_source_sha256
                and attestation.candidate_id == candidate_id
                and attestation.benchmark_result_sha256 == result_digest
                and attestation.evidence_sha256 == evidence_digest
            )
            if exact:
                matching_runs.append(attestation.run)
            else:
                issues.append("Reproduction " + attestation.run.run_id + " is stale or mismatched and was excluded.")

        if result is None or result.outcome != "COMPLETED_WITH_EVIDENCE":
            reproduction_status = "INSUFFICIENT"
            issues.append("A completed benchmark result is required before reproduction can be assessed.")
            env_count = 0
            matching_count = 0
        elif not matching_runs:
            reproduction_status = "INSUFFICIENT"
            env_count = 0
            matching_count = 0
            issues.append("No exact candidate-bound reproduction runs were supplied.")
        else:
            baseline = next((x for x in matching_runs if x.run_id == "BASELINE"), None)
            if baseline is None:
                # The first supplied exact run is the baseline; all others are independent reproductions.
                baseline = matching_runs[0]
            repro_runs = tuple(x for x in matching_runs if x.run_id != baseline.run_id)
            audit = audit_reproductions(
                "case-review:" + case_id, (baseline,), repro_runs,
                minimum_independent_environments=minimum_independent_environments,
            )
            assessment = audit.assessments[0]
            reproduction_status = assessment.status
            env_count = assessment.independent_environment_count
            matching_count = assessment.matching_result_count
            issues.extend(assessment.reasons)

        provisional = CaseReviewReproductionAssessment(
            case_id=case_id, statement_id=case.statement_id,
            statement_version=case.statement_version, candidate_id=candidate_id,
            benchmark_result_sha256=result_digest, evidence_sha256=evidence_digest,
            review_status=review_status, reproduction_status=reproduction_status,
            reviewer_count=len(matched_reviews), supporting_reviewers=support,
            challenging_reviewers=challenge, inconclusive_reviewers=inconclusive,
            rejecting_reviewers=rejected,
            reproduction_run_ids=tuple(x.run_id for x in matching_runs),
            independent_environment_count=env_count,
            matching_reproduction_count=matching_count,
            unresolved_issues=tuple(issues), assessment_sha256="",
        )
        assessments.append(CaseReviewReproductionAssessment(
            **{**asdict(provisional), "assessment_sha256": _digest(asdict(provisional))}
        ))

    count = len(assessments)
    ready = sum(x.review_status == "REVIEW_READY" for x in assessments)
    reproduced = sum(x.reproduction_status == "REPRODUCED" for x in assessments)
    blocked = sum(x.review_status == "INSUFFICIENT_INDEPENDENT_REVIEW"
                  or x.reproduction_status not in {"REPRODUCED"} for x in assessments)
    challenged = sum(x.review_status == "CHALLENGED" for x in assessments)
    rejected = sum(x.review_status == "REJECTED" for x in assessments)
    payload = {
        "benchmark_id": corpus.benchmark_id, "corpus_sha256": corpus.corpus_sha256,
        "benchmark_report_sha256": benchmark_report.report_sha256,
        "corpus_evaluation_status": corpus_evaluation.status,
        "assessments": [asdict(x) for x in assessments], "case_count": count,
        "review_ready_case_count": ready, "reproduced_case_count": reproduced,
        "blocked_case_count": blocked, "challenged_case_count": challenged,
        "rejected_case_count": rejected, "proof_validity": "NOT_VERIFIED",
        "claim_state_mutated": False,
    }
    return IndependentReviewReproductionReport(
        benchmark_id=corpus.benchmark_id, corpus_sha256=corpus.corpus_sha256,
        benchmark_report_sha256=benchmark_report.report_sha256,
        corpus_evaluation_status=corpus_evaluation.status,
        assessments=tuple(assessments), case_count=count,
        review_ready_case_count=ready, reproduced_case_count=reproduced,
        blocked_case_count=blocked, challenged_case_count=challenged,
        rejected_case_count=rejected, report_sha256=_digest(payload),
    )


def validate_independent_review_reproduction_report(
    report: IndependentReviewReproductionReport,
) -> None:
    if not isinstance(report, IndependentReviewReproductionReport) or not report.assessments:
        raise ValueError("non-empty IndependentReviewReproductionReport required")
    if report.proof_validity != "NOT_VERIFIED" or report.claim_state_mutated is not False:
        raise ValueError("review/reproduction report cannot promote proof validity or mutate claims")
    for item in report.assessments:
        if item.proof_validity != "NOT_VERIFIED" or item.claim_state_mutated is not False:
            raise ValueError("case assessment violates proof-state invariant")
        if item.assessment_sha256 != _digest({
            **asdict(item), "assessment_sha256": ""
        }):
            raise ValueError("case assessment digest mismatch")
    assessments = report.assessments
    expected = (
        len(assessments),
        sum(x.review_status == "REVIEW_READY" for x in assessments),
        sum(x.reproduction_status == "REPRODUCED" for x in assessments),
        sum(x.review_status == "INSUFFICIENT_INDEPENDENT_REVIEW"
            or x.reproduction_status != "REPRODUCED" for x in assessments),
        sum(x.review_status == "CHALLENGED" for x in assessments),
        sum(x.review_status == "REJECTED" for x in assessments),
    )
    actual = (report.case_count, report.review_ready_case_count,
              report.reproduced_case_count, report.blocked_case_count,
              report.challenged_case_count, report.rejected_case_count)
    if actual != expected:
        raise ValueError("review/reproduction aggregate metrics mismatch")
    payload = {
        "benchmark_id": report.benchmark_id, "corpus_sha256": report.corpus_sha256,
        "benchmark_report_sha256": report.benchmark_report_sha256,
        "corpus_evaluation_status": report.corpus_evaluation_status,
        "assessments": [asdict(x) for x in assessments], "case_count": report.case_count,
        "review_ready_case_count": report.review_ready_case_count,
        "reproduced_case_count": report.reproduced_case_count,
        "blocked_case_count": report.blocked_case_count,
        "challenged_case_count": report.challenged_case_count,
        "rejected_case_count": report.rejected_case_count,
        "proof_validity": "NOT_VERIFIED", "claim_state_mutated": False,
    }
    if report.report_sha256 != _digest(payload):
        raise ValueError("review/reproduction report digest mismatch")
