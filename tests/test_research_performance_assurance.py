import unittest
from dataclasses import replace

from imia.formal_statement_registry import FormalStatementRegistry, register_statement
from imia.millennium_adapters import list_problem_adapters
from imia.mathematical_benchmark import run_benchmark
from imia.problem_benchmark_corpus import build_problem_benchmark_corpus, evaluate_problem_benchmark
from imia.independent_mathematical_review import (
    CandidateCaseBinding, create_independent_case_review,
    create_case_reproduction_attestation, assess_independent_reviews_and_reproduction,
)
from imia.reproduction_audit import EnvironmentFingerprint, ReproductionRun
from imia.research_performance_assurance import (
    build_research_performance_assurance_report,
    validate_research_performance_assurance_report,
)


def setup_assurance(benchmark_status="PASS", include_reviews=True, include_reproductions=True):
    registry = FormalStatementRegistry()
    for adapter in list_problem_adapters(include_solved=True):
        registry = register_statement(
            registry, problem_id=adapter.problem_id,
            statement_id=adapter.problem_id + "-registered",
            source_reference="synthetic:" + adapter.problem_id,
            source_bytes=("source:" + adapter.problem_id).encode(),
            statement_text="Synthetic exact statement for " + adapter.problem_id,
            assumptions=("synthetic assumption",),
            scope="Synthetic test scope only.",
        )
    corpus = build_problem_benchmark_corpus(registry, benchmark_id="assurance-154")
    benchmark = run_benchmark(
        corpus.benchmark_id, tuple(x.to_benchmark_case() for x in corpus.cases),
        lambda case, stage: {
            "status": benchmark_status,
            "evidence": {"case": case.case_id, "stage": stage},
            "proof_validity": "NOT_VERIFIED", "claim_state_mutated": False,
        },
    )
    evaluation = evaluate_problem_benchmark(corpus, registry, benchmark)
    bindings = tuple(CandidateCaseBinding(
        case_id=r.case_id, candidate_id="candidate:" + r.case_id,
        benchmark_result_sha256=r.result_sha256,
        formal_source_sha256="a" * 64, evidence_sha256="b" * 64,
    ) for r in benchmark.case_results)
    reviews, runs = [], []
    for case, binding, result in zip(corpus.cases, bindings, benchmark.case_results):
        if include_reviews:
            for i in range(2):
                reviews.append(create_independent_case_review(
                    review_id=case.case_id + ":review:" + str(i),
                    case_id=case.case_id, statement_id=case.statement_id,
                    statement_version=case.statement_version,
                    statement_text_sha256=case.statement_text_sha256,
                    source_sha256=case.source_sha256, candidate_id=binding.candidate_id,
                    benchmark_result_sha256=binding.benchmark_result_sha256,
                    evidence_sha256=binding.evidence_sha256,
                    reviewer_id="reviewer-" + str(i),
                    organization="organization-" + str(i), decision="SUPPORT",
                    review_scope="synthetic assessment", rationale="synthetic only",
                ))
        if include_reproductions:
            fp = EnvironmentFingerprint(
                source_sha256="a" * 64, toolchain={"lean": "4.12.0"},
                dependencies={"mathlib": "v4.12.0"}, platform="linux",
                architecture="x86_64",
            )
            for i in range(3):
                run = ReproductionRun(
                    run_id=case.case_id + (":BASELINE" if i == 0 else ":run:" + str(i)),
                    case_id=case.case_id, environment_id="env-" + str(i),
                    runner_id="runner-" + str(i), fingerprint=fp,
                    outcome="COMPLETED_WITH_EVIDENCE",
                    result_sha256=result.result_sha256, evidence_sha256="b" * 64,
                )
                runs.append(create_case_reproduction_attestation(
                    run=run, statement_id=case.statement_id,
                    statement_version=case.statement_version,
                    statement_text_sha256=case.statement_text_sha256,
                    source_sha256=case.source_sha256, candidate_id=binding.candidate_id,
                    benchmark_result_sha256=result.result_sha256,
                    evidence_sha256="b" * 64,
                ))
    review_report = assess_independent_reviews_and_reproduction(
        corpus, registry, benchmark, evaluation, bindings, tuple(reviews), tuple(runs),
    )
    return corpus, benchmark, evaluation, review_report


class ResearchPerformanceAssuranceTests(unittest.TestCase):
    def test_complete_synthetic_pipeline_is_ready_for_external_review(self):
        corpus, benchmark, evaluation, review = setup_assurance()
        report = build_research_performance_assurance_report(
            corpus, benchmark, evaluation, review,
        )
        self.assertEqual(report.final_status, "RESEARCH_ASSURANCE_READY_FOR_EXTERNAL_REVIEW")
        self.assertEqual(report.external_review_ready_problem_count, 7)
        self.assertEqual(report.proof_validity, "NOT_VERIFIED")
        self.assertFalse(report.claim_state_mutated)
        validate_research_performance_assurance_report(report)

    def test_report_contains_all_seven_problem_adapters(self):
        corpus, benchmark, evaluation, review = setup_assurance()
        report = build_research_performance_assurance_report(corpus, benchmark, evaluation, review)
        self.assertEqual(report.problem_count, 7)
        self.assertEqual({x.problem_id for x in report.summaries},
                         {x.problem_id for x in corpus.cases})

    def test_poincare_is_preserved_as_historical_positive_control(self):
        corpus, benchmark, evaluation, review = setup_assurance()
        report = build_research_performance_assurance_report(corpus, benchmark, evaluation, review)
        item = next(x for x in report.summaries if x.problem_id == "poincare-conjecture")
        self.assertEqual(item.benchmark_mode, "HISTORICAL_POSITIVE_CONTROL")

    def test_open_problems_remain_open_in_report(self):
        corpus, benchmark, evaluation, review = setup_assurance()
        report = build_research_performance_assurance_report(corpus, benchmark, evaluation, review)
        self.assertEqual(sum(x.problem_status == "OPEN" for x in report.summaries), 6)

    def test_missing_reviews_yield_incomplete_assurance(self):
        corpus, benchmark, evaluation, review = setup_assurance(include_reviews=False)
        report = build_research_performance_assurance_report(corpus, benchmark, evaluation, review)
        self.assertEqual(report.final_status, "INCOMPLETE")
        self.assertEqual(report.external_review_ready_problem_count, 0)

    def test_missing_reproductions_yield_incomplete_assurance(self):
        corpus, benchmark, evaluation, review = setup_assurance(include_reproductions=False)
        report = build_research_performance_assurance_report(corpus, benchmark, evaluation, review)
        self.assertEqual(report.final_status, "INCOMPLETE")

    def test_blocked_benchmark_is_not_ready(self):
        corpus, benchmark, evaluation, review = setup_assurance("BLOCKED")
        report = build_research_performance_assurance_report(corpus, benchmark, evaluation, review)
        self.assertEqual(report.final_status, "INCOMPLETE")
        self.assertEqual(report.blocked_problem_count, 7)

    def test_failed_benchmark_is_rejected(self):
        corpus, benchmark, evaluation, review = setup_assurance("FAIL")
        report = build_research_performance_assurance_report(corpus, benchmark, evaluation, review)
        self.assertEqual(report.final_status, "REJECTED")
        self.assertEqual(report.failed_problem_count, 7)

    def test_exact_benchmark_report_digest_is_required(self):
        corpus, benchmark, evaluation, review = setup_assurance()
        with self.assertRaisesRegex(ValueError, "exact benchmark report"):
            build_research_performance_assurance_report(
                corpus, benchmark, replace(evaluation, report_sha256="0" * 64), review,
            )

    def test_exact_corpus_digest_is_required(self):
        corpus, benchmark, evaluation, review = setup_assurance()
        with self.assertRaisesRegex(ValueError, "corpus digest"):
            build_research_performance_assurance_report(
                corpus, benchmark, replace(evaluation, corpus_sha256="0" * 64), review,
            )

    def test_exact_review_benchmark_binding_is_required(self):
        corpus, benchmark, evaluation, review = setup_assurance()
        with self.assertRaisesRegex(ValueError, "exact benchmark report"):
            build_research_performance_assurance_report(
                corpus, benchmark, evaluation,
                replace(review, benchmark_report_sha256="0" * 64),
            )

    def test_summary_digest_tampering_is_rejected(self):
        corpus, benchmark, evaluation, review = setup_assurance()
        report = build_research_performance_assurance_report(corpus, benchmark, evaluation, review)
        broken_summary = replace(report.summaries[0], summary_sha256="0" * 64)
        broken = replace(report, summaries=(broken_summary,) + report.summaries[1:])
        with self.assertRaisesRegex(ValueError, "summary digest"):
            validate_research_performance_assurance_report(broken)

    def test_report_digest_tampering_is_rejected(self):
        corpus, benchmark, evaluation, review = setup_assurance()
        report = build_research_performance_assurance_report(corpus, benchmark, evaluation, review)
        with self.assertRaisesRegex(ValueError, "assurance report digest"):
            validate_research_performance_assurance_report(
                replace(report, assurance_sha256="0" * 64)
            )

    def test_proof_promotion_is_rejected(self):
        corpus, benchmark, evaluation, review = setup_assurance()
        report = build_research_performance_assurance_report(corpus, benchmark, evaluation, review)
        with self.assertRaisesRegex(ValueError, "cannot promote"):
            validate_research_performance_assurance_report(
                replace(report, proof_validity="PROVED")
            )

    def test_claim_mutation_is_rejected(self):
        corpus, benchmark, evaluation, review = setup_assurance()
        report = build_research_performance_assurance_report(corpus, benchmark, evaluation, review)
        with self.assertRaisesRegex(ValueError, "cannot promote"):
            validate_research_performance_assurance_report(
                replace(report, claim_state_mutated=True)
            )

    def test_challenged_review_is_not_ready(self):
        corpus, benchmark, evaluation, review = setup_assurance()
        from imia.independent_mathematical_review import _digest
        items = list(review.assessments)
        first = items[0]
        changed = replace(first, review_status="CHALLENGED", challenging_reviewers=("reviewer-x",),
                          assessment_sha256="")
        changed = replace(changed, assessment_sha256=_digest({**changed.__dict__, "assessment_sha256": ""}))
        items[0] = changed
        payload = {
            "benchmark_id": review.benchmark_id, "corpus_sha256": review.corpus_sha256,
            "benchmark_report_sha256": review.benchmark_report_sha256,
            "corpus_evaluation_status": review.corpus_evaluation_status,
            "assessments": [x.__dict__ for x in items], "case_count": review.case_count,
            "review_ready_case_count": review.review_ready_case_count,
            "reproduced_case_count": review.reproduced_case_count,
            "blocked_case_count": review.blocked_case_count,
            "challenged_case_count": review.challenged_case_count + 1,
            "rejected_case_count": review.rejected_case_count, "proof_validity": "NOT_VERIFIED",
            "claim_state_mutated": False,
        }
        altered_review = replace(review, assessments=tuple(items),
                                 challenged_case_count=review.challenged_case_count + 1,
                                 report_sha256=_digest(payload))
        report = build_research_performance_assurance_report(
            corpus, benchmark, evaluation, altered_review,
        )
        self.assertEqual(report.final_status, "CHALLENGED")


    def test_forged_corpus_evaluation_status_is_rejected(self):
        corpus, benchmark, evaluation, review = setup_assurance()
        forged = replace(evaluation, status="INCOMPLETE")
        with self.assertRaisesRegex(ValueError, "metrics/status"):
            build_research_performance_assurance_report(corpus, benchmark, forged, review)


if __name__ == "__main__":
    unittest.main()
