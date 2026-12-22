import unittest
from dataclasses import replace

from imia.formal_statement_registry import FormalStatementRegistry, register_statement
from imia.mathematical_benchmark import run_benchmark
from imia.millennium_adapters import list_problem_adapters
from imia.problem_benchmark_corpus import build_problem_benchmark_corpus, evaluate_problem_benchmark
from imia.reproduction_audit import EnvironmentFingerprint, ReproductionRun
from imia.independent_mathematical_review import (
    CandidateCaseBinding, create_independent_case_review,
    create_case_reproduction_attestation,
    assess_independent_reviews_and_reproduction,
    validate_independent_review_reproduction_report,
)


FORMAL_SOURCE = "a" * 64
EVIDENCE = "b" * 64


def make_registry():
    registry = FormalStatementRegistry()
    for adapter in list_problem_adapters(include_solved=True):
        registry = register_statement(
            registry, problem_id=adapter.problem_id,
            statement_id=adapter.problem_id + "-registered",
            source_reference="test-source:" + adapter.problem_id,
            source_bytes=("source:" + adapter.problem_id).encode(),
            statement_text="Synthetic exact statement for " + adapter.problem_id,
            assumptions=("synthetic test assumption",),
            scope="Synthetic scope; not an authoritative formalization.",
        )
    return registry


def setup_case():
    registry = make_registry()
    corpus = build_problem_benchmark_corpus(registry, benchmark_id="review-153")
    benchmark = run_benchmark(
        corpus.benchmark_id, tuple(x.to_benchmark_case() for x in corpus.cases),
        lambda case, stage: {
            "status": "PASS", "evidence": {"case": case.case_id, "stage": stage},
            "proof_validity": "NOT_VERIFIED", "claim_state_mutated": False,
        },
    )
    evaluation = evaluate_problem_benchmark(corpus, registry, benchmark)
    bindings = tuple(CandidateCaseBinding(
        case_id=result.case_id, candidate_id="candidate:" + result.case_id,
        benchmark_result_sha256=result.result_sha256,
        formal_source_sha256=FORMAL_SOURCE, evidence_sha256=EVIDENCE,
    ) for result in benchmark.case_results)
    return registry, corpus, benchmark, evaluation, bindings


def make_reviews(case, binding, decisions=("SUPPORT", "SUPPORT")):
    records = []
    for i, decision in enumerate(decisions):
        records.append(create_independent_case_review(
            review_id="review-" + str(i), case_id=case.case_id,
            statement_id=case.statement_id, statement_version=case.statement_version,
            statement_text_sha256=case.statement_text_sha256,
            source_sha256=case.source_sha256, candidate_id=binding.candidate_id,
            benchmark_result_sha256=binding.benchmark_result_sha256,
            evidence_sha256=binding.evidence_sha256,
            reviewer_id="reviewer-" + str(i), organization="org-" + str(i),
            decision=decision, review_scope="candidate and evidence review",
            rationale="Synthetic reviewer rationale.",
        ))
    return tuple(records)


def make_reproductions(case, binding, count=3, wrong_source=False):
    result = binding.benchmark_result_sha256
    records = []
    for i in range(count):
        fingerprint = EnvironmentFingerprint(
            source_sha256=("c" * 64 if wrong_source and i else FORMAL_SOURCE),
            toolchain={"lean": "4.12.0"}, dependencies={"mathlib": "v4.12.0"},
            platform="linux", architecture="x86_64",
        )
        run = ReproductionRun(
            run_id="run-" + str(i), case_id=case.case_id,
            environment_id="environment-" + str(i), runner_id="runner-" + str(i),
            fingerprint=fingerprint, outcome="COMPLETED_WITH_EVIDENCE",
            result_sha256=result, evidence_sha256=EVIDENCE,
        )
        records.append(create_case_reproduction_attestation(
            run=run, statement_id=case.statement_id,
            statement_version=case.statement_version,
            statement_text_sha256=case.statement_text_sha256,
            source_sha256=case.source_sha256, candidate_id=binding.candidate_id,
            benchmark_result_sha256=result, evidence_sha256=EVIDENCE,
        ))
    return tuple(records)


class IndependentMathematicalReviewTests(unittest.TestCase):
    def test_complete_case_is_review_ready_and_reproduced(self):
        registry, corpus, benchmark, evaluation, bindings = setup_case()
        case = corpus.cases[0]
        binding = bindings[0]
        report = assess_independent_reviews_and_reproduction(
            corpus, registry, benchmark, evaluation, bindings,
            make_reviews(case, binding), make_reproductions(case, binding),
        )
        item = next(x for x in report.assessments if x.case_id == case.case_id)
        self.assertEqual(item.review_status, "REVIEW_READY")
        self.assertEqual(item.reproduction_status, "REPRODUCED")
        self.assertEqual(report.proof_validity, "NOT_VERIFIED")
        self.assertFalse(report.claim_state_mutated)
        validate_independent_review_reproduction_report(report)

    def test_report_covers_all_seven_problem_adapters(self):
        registry, corpus, benchmark, evaluation, bindings = setup_case()
        report = assess_independent_reviews_and_reproduction(
            corpus, registry, benchmark, evaluation, bindings, (), (),
        )
        self.assertEqual(report.case_count, 7)
        self.assertEqual(report.blocked_case_count, 7)

    def test_poincare_remains_historical_positive_control(self):
        registry, corpus, benchmark, evaluation, bindings = setup_case()
        poincare = next(x for x in corpus.cases if x.problem_id == "poincare-conjecture")
        self.assertEqual(poincare.benchmark_mode, "HISTORICAL_POSITIVE_CONTROL")
        report = assess_independent_reviews_and_reproduction(
            corpus, registry, benchmark, evaluation, bindings, (), (),
        )
        self.assertEqual(report.proof_validity, "NOT_VERIFIED")

    def test_missing_candidate_binding_blocks_review(self):
        registry, corpus, benchmark, evaluation, bindings = setup_case()
        report = assess_independent_reviews_and_reproduction(
            corpus, registry, benchmark, evaluation, bindings[1:], (), (),
        )
        item = next(x for x in report.assessments if x.case_id == corpus.cases[0].case_id)
        self.assertEqual(item.review_status, "INSUFFICIENT_INDEPENDENT_REVIEW")

    def test_review_is_bound_to_exact_candidate_and_benchmark_digest(self):
        registry, corpus, benchmark, evaluation, bindings = setup_case()
        case, binding = corpus.cases[0], bindings[0]
        review = create_independent_case_review(
            review_id="stale", case_id=case.case_id, statement_id=case.statement_id,
            statement_version=case.statement_version,
            statement_text_sha256=case.statement_text_sha256,
            source_sha256=case.source_sha256, candidate_id=binding.candidate_id,
            benchmark_result_sha256="0" * 64, evidence_sha256=EVIDENCE,
            reviewer_id="r1", organization="org1", decision="SUPPORT",
            review_scope="scope", rationale="stale result digest",
        )
        report = assess_independent_reviews_and_reproduction(
            corpus, registry, benchmark, evaluation, bindings, (review,), (),
        )
        item = next(x for x in report.assessments if x.case_id == case.case_id)
        self.assertEqual(item.reviewer_count, 0)
        self.assertTrue(any("stale or mismatched" in x for x in item.unresolved_issues))

    def test_challenge_blocks_positive_review(self):
        registry, corpus, benchmark, evaluation, bindings = setup_case()
        case, binding = corpus.cases[0], bindings[0]
        reviews = make_reviews(case, binding, ("SUPPORT", "CHALLENGE"))
        report = assess_independent_reviews_and_reproduction(
            corpus, registry, benchmark, evaluation, bindings, reviews, (),
        )
        item = next(x for x in report.assessments if x.case_id == case.case_id)
        self.assertEqual(item.review_status, "CHALLENGED")

    def test_reject_decision_is_preserved(self):
        registry, corpus, benchmark, evaluation, bindings = setup_case()
        case, binding = corpus.cases[0], bindings[0]
        reviews = make_reviews(case, binding, ("REJECT",))
        report = assess_independent_reviews_and_reproduction(
            corpus, registry, benchmark, evaluation, bindings, reviews, (),
        )
        item = next(x for x in report.assessments if x.case_id == case.case_id)
        self.assertEqual(item.review_status, "REJECTED")
        self.assertEqual(item.rejecting_reviewers, ("reviewer-0",))

    def test_inconclusive_decision_is_preserved(self):
        registry, corpus, benchmark, evaluation, bindings = setup_case()
        case, binding = corpus.cases[0], bindings[0]
        reviews = make_reviews(case, binding, ("INCONCLUSIVE",))
        report = assess_independent_reviews_and_reproduction(
            corpus, registry, benchmark, evaluation, bindings, reviews, (),
        )
        item = next(x for x in report.assessments if x.case_id == case.case_id)
        self.assertEqual(item.review_status, "INCONCLUSIVE")

    def test_duplicate_reviewer_ids_are_rejected(self):
        registry, corpus, benchmark, evaluation, bindings = setup_case()
        case, binding = corpus.cases[0], bindings[0]
        first = make_reviews(case, binding)[0]
        second = replace(first, review_id="another-review")
        from imia.independent_mathematical_review import _digest
        second = replace(second, review_sha256=_digest(second.payload()))
        with self.assertRaisesRegex(ValueError, "reviewer IDs must be globally unique"):
            assess_independent_reviews_and_reproduction(
                corpus, registry, benchmark, evaluation, bindings, (first, second), (),
            )

    def test_insufficient_reproduction_runs_are_not_reproduced(self):
        registry, corpus, benchmark, evaluation, bindings = setup_case()
        case, binding = corpus.cases[0], bindings[0]
        report = assess_independent_reviews_and_reproduction(
            corpus, registry, benchmark, evaluation, bindings,
            make_reviews(case, binding), make_reproductions(case, binding, count=2),
        )
        item = next(x for x in report.assessments if x.case_id == case.case_id)
        self.assertEqual(item.reproduction_status, "INSUFFICIENT_INDEPENDENT_RUNS")

    def test_formal_source_fingerprint_mismatch_is_excluded(self):
        registry, corpus, benchmark, evaluation, bindings = setup_case()
        case, binding = corpus.cases[0], bindings[0]
        report = assess_independent_reviews_and_reproduction(
            corpus, registry, benchmark, evaluation, bindings,
            make_reviews(case, binding),
            make_reproductions(case, binding, wrong_source=True),
        )
        item = next(x for x in report.assessments if x.case_id == case.case_id)
        self.assertNotEqual(item.reproduction_status, "REPRODUCED")
        self.assertTrue(any("mismatched" in x for x in item.unresolved_issues))

    def test_corpus_evaluation_cannot_be_reused_with_another_report(self):
        registry, corpus, benchmark, evaluation, bindings = setup_case()
        altered = replace(evaluation, report_sha256="0" * 64)
        with self.assertRaisesRegex(ValueError, "does not match"):
            assess_independent_reviews_and_reproduction(
                corpus, registry, benchmark, altered, bindings, (), (),
            )

    def test_duplicate_candidate_case_binding_is_rejected(self):
        registry, corpus, benchmark, evaluation, bindings = setup_case()
        with self.assertRaisesRegex(ValueError, "exactly one candidate binding"):
            assess_independent_reviews_and_reproduction(
                corpus, registry, benchmark, evaluation, bindings + (bindings[0],), (), (),
            )

    def test_report_digest_tampering_is_rejected(self):
        registry, corpus, benchmark, evaluation, bindings = setup_case()
        report = assess_independent_reviews_and_reproduction(
            corpus, registry, benchmark, evaluation, bindings, (), (),
        )
        with self.assertRaisesRegex(ValueError, "report digest mismatch"):
            validate_independent_review_reproduction_report(
                replace(report, report_sha256="0" * 64)
            )

    def test_proof_promotion_is_rejected(self):
        registry, corpus, benchmark, evaluation, bindings = setup_case()
        report = assess_independent_reviews_and_reproduction(
            corpus, registry, benchmark, evaluation, bindings, (), (),
        )
        with self.assertRaisesRegex(ValueError, "cannot promote"):
            validate_independent_review_reproduction_report(
                replace(report, proof_validity="PROVED")
            )


if __name__ == "__main__":
    unittest.main()
