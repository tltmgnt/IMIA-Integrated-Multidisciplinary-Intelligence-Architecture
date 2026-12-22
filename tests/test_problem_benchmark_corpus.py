import unittest
from dataclasses import replace

from imia.formal_statement_registry import FormalStatementRegistry, register_statement
from imia.mathematical_benchmark import PIPELINE_STAGES, run_benchmark
from imia.millennium_adapters import list_problem_adapters
from imia.problem_benchmark_corpus import (
    build_problem_benchmark_corpus, evaluate_problem_benchmark,
    validate_problem_benchmark_corpus,
)


def make_registry():
    registry = FormalStatementRegistry()
    for adapter in list_problem_adapters():
        registry = register_statement(
            registry, problem_id=adapter.problem_id,
            statement_id=adapter.problem_id + "-registered-statement",
            source_reference="test-source:" + adapter.problem_id,
            source_bytes=("source:" + adapter.problem_id).encode(),
            statement_text="Registered exact test statement for " + adapter.problem_id,
            assumptions=("explicit test assumption",),
            scope="Synthetic test scope; not an authoritative problem formalization.",
        )
    return registry


def make_report(corpus, status="PASS"):
    cases = tuple(item.to_benchmark_case() for item in corpus.cases)
    return run_benchmark(
        corpus.benchmark_id, cases,
        lambda case, stage: {
            "status": status, "evidence": {"case": case.case_id, "stage": stage},
            "proof_validity": "NOT_VERIFIED", "claim_state_mutated": False,
        },
    )


class ProblemBenchmarkCorpusTests(unittest.TestCase):
    def test_builds_seven_problem_cases(self):
        corpus = build_problem_benchmark_corpus(make_registry(), benchmark_id="mbc-152")
        self.assertEqual(corpus.problem_count, 7)
        self.assertEqual(len(corpus.cases), 7)

    def test_covers_six_open_and_one_solved_positive_control(self):
        corpus = build_problem_benchmark_corpus(make_registry(), benchmark_id="mbc-152")
        self.assertEqual(sum(x.benchmark_mode == "OPEN_PROBLEM_RESEARCH" for x in corpus.cases), 6)
        self.assertEqual(sum(x.benchmark_mode == "HISTORICAL_POSITIVE_CONTROL" for x in corpus.cases), 1)

    def test_missing_problem_statement_blocks_build(self):
        registry = FormalStatementRegistry()
        adapter = list_problem_adapters()[0]
        registry = register_statement(
            registry, problem_id=adapter.problem_id, statement_id="only-one",
            source_reference="src", source_bytes=b"src", statement_text="Statement",
            assumptions=(), scope="scope",
        )
        with self.assertRaisesRegex(ValueError, "missing registered statement"):
            build_problem_benchmark_corpus(registry, benchmark_id="missing")

    def test_ambiguous_active_statements_block_build(self):
        registry = make_registry()
        adapter = list_problem_adapters()[0]
        registry = register_statement(
            registry, problem_id=adapter.problem_id, statement_id="second-active",
            source_reference="test-source:second", source_bytes=b"second source",
            statement_text="A second separately registered statement.",
            assumptions=(), scope="Second scope",
        )
        with self.assertRaisesRegex(ValueError, "ambiguous active statement"):
            build_problem_benchmark_corpus(registry, benchmark_id="ambiguous")

    def test_all_cases_require_full_pipeline(self):
        corpus = build_problem_benchmark_corpus(make_registry(), benchmark_id="mbc-152")
        self.assertTrue(all(x.required_stages == PIPELINE_STAGES for x in corpus.cases))

    def test_tracks_and_evidence_are_problem_specific(self):
        corpus = build_problem_benchmark_corpus(make_registry(), benchmark_id="mbc-152")
        for case, adapter in zip(corpus.cases, list_problem_adapters()):
            self.assertEqual(case.research_tracks, adapter.research_tracks)
            self.assertEqual(case.required_evidence, adapter.required_evidence)

    def test_corpus_validation(self):
        registry = make_registry()
        corpus = build_problem_benchmark_corpus(registry, benchmark_id="mbc-152")
        validate_problem_benchmark_corpus(corpus, registry)

    def test_rejects_missing_adapter_case(self):
        registry = make_registry()
        corpus = build_problem_benchmark_corpus(registry, benchmark_id="mbc-152")
        broken = replace(corpus, cases=corpus.cases[:-1], problem_count=6)
        with self.assertRaisesRegex(ValueError, "exactly one case"):
            validate_problem_benchmark_corpus(broken, registry)

    def test_rejects_case_digest_tampering(self):
        registry = make_registry()
        corpus = build_problem_benchmark_corpus(registry, benchmark_id="mbc-152")
        broken_case = replace(corpus.cases[0], scope="tampered")
        broken = replace(corpus, cases=(broken_case,) + corpus.cases[1:])
        with self.assertRaisesRegex(ValueError, "case digest"):
            validate_problem_benchmark_corpus(broken, registry)

    def test_rejects_corpus_digest_tampering(self):
        registry = make_registry()
        corpus = build_problem_benchmark_corpus(registry, benchmark_id="mbc-152")
        with self.assertRaisesRegex(ValueError, "corpus digest"):
            validate_problem_benchmark_corpus(replace(corpus, corpus_sha256="0" * 64), registry)

    def test_rejects_wrong_statement_binding(self):
        registry = make_registry()
        corpus = build_problem_benchmark_corpus(registry, benchmark_id="mbc-152")
        wrong = replace(corpus.cases[0], statement_text_sha256="0" * 64)
        broken = replace(corpus, cases=(wrong,) + corpus.cases[1:])
        with self.assertRaisesRegex(ValueError, "case digest"):
            validate_problem_benchmark_corpus(broken, registry)

    def test_rejects_unknown_statement_version(self):
        registry = make_registry()
        corpus = build_problem_benchmark_corpus(registry, benchmark_id="mbc-152")
        wrong = replace(corpus.cases[0], statement_version=99, case_sha256="")
        from imia.problem_benchmark_corpus import _digest
        wrong = replace(wrong, case_sha256=_digest(wrong.payload()))
        broken = replace(corpus, cases=(wrong,) + corpus.cases[1:])
        from imia.problem_benchmark_corpus import _digest as digest
        from imia.problem_benchmark_corpus import _corpus_payload
        broken = replace(broken, corpus_sha256=digest(_corpus_payload(broken.benchmark_id, broken.cases)))
        with self.assertRaisesRegex(ValueError, "unregistered statement"):
            validate_problem_benchmark_corpus(broken, registry)

    def test_complete_report_is_only_ready_for_review(self):
        registry = make_registry()
        corpus = build_problem_benchmark_corpus(registry, benchmark_id="mbc-152")
        result = evaluate_problem_benchmark(corpus, registry, make_report(corpus))
        self.assertEqual(result.status, "BENCHMARK_COMPLETE_FOR_REVIEW")
        self.assertEqual(result.proof_validity, "NOT_VERIFIED")
        self.assertFalse(result.claim_state_mutated)

    def test_blocked_stages_make_corpus_incomplete(self):
        registry = make_registry()
        corpus = build_problem_benchmark_corpus(registry, benchmark_id="mbc-152")
        result = evaluate_problem_benchmark(corpus, registry, make_report(corpus, "BLOCKED"))
        self.assertEqual(result.status, "INCOMPLETE")
        self.assertEqual(result.blocked_case_count, 7)

    def test_failed_stages_reject_evaluation(self):
        registry = make_registry()
        corpus = build_problem_benchmark_corpus(registry, benchmark_id="mbc-152")
        result = evaluate_problem_benchmark(corpus, registry, make_report(corpus, "FAIL"))
        self.assertEqual(result.status, "REJECTED")
        self.assertEqual(result.failed_case_count, 7)

    def test_partial_report_is_incomplete(self):
        registry = make_registry()
        corpus = build_problem_benchmark_corpus(registry, benchmark_id="mbc-152")
        report = run_benchmark(
            corpus.benchmark_id, tuple(x.to_benchmark_case() for x in corpus.cases[:-1]),
            lambda case, stage: {"status": "PASS", "evidence": {"ok": True}},
        )
        result = evaluate_problem_benchmark(corpus, registry, report)
        self.assertEqual(result.status, "INCOMPLETE")
        self.assertEqual(len(result.missing_case_ids), 1)

    def test_unexpected_case_rejected(self):
        registry = make_registry()
        corpus = build_problem_benchmark_corpus(registry, benchmark_id="mbc-152")
        cases = tuple(x.to_benchmark_case() for x in corpus.cases) + (
            type(corpus.cases[0].to_benchmark_case())(
                case_id="unexpected", problem_statement="x", expected_claim_id="x",
            ),
        )
        report = run_benchmark(corpus.benchmark_id, cases, lambda c, s: {"status": "PASS"})
        result = evaluate_problem_benchmark(corpus, registry, report)
        self.assertEqual(result.status, "REJECTED")
        self.assertEqual(result.unexpected_case_ids, ("unexpected",))

    def test_evidence_digest_coverage_required(self):
        registry = make_registry()
        corpus = build_problem_benchmark_corpus(registry, benchmark_id="mbc-152")
        report = run_benchmark(
            corpus.benchmark_id, tuple(x.to_benchmark_case() for x in corpus.cases),
            lambda c, s: {"status": "PASS"},
        )
        result = evaluate_problem_benchmark(corpus, registry, report)
        self.assertEqual(result.status, "INCOMPLETE")


if __name__ == "__main__":
    unittest.main()
