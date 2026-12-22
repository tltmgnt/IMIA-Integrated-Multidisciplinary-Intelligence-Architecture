import unittest
from dataclasses import replace

from imia.mathematical_benchmark import PIPELINE_STAGES
from imia.millennium_research_evaluation import (
    PROBLEM_ADAPTERS, evaluate_millennium_research,
    validate_millennium_evaluation_report,
)


class MillenniumResearchEvaluationTests(unittest.TestCase):
    def runner(self, case, stage):
        return {
            "status": "PASS",
            "evidence": {
                "candidates_generated": 2 if stage == "LEMMA_CANDIDATE_GENERATION" else 0,
                "proof_obligations_total": 3 if stage == "STRUCTURAL_DECOMPOSITION" else 0,
                "proof_obligations_covered": 2 if stage == "STRUCTURAL_DECOMPOSITION" else 0,
                "dependencies_total": 2 if stage == "DEPENDENCY_SCHEDULING" else 0,
                "dependencies_resolved": 1 if stage == "DEPENDENCY_SCHEDULING" else 0,
            },
            "details": "synthetic adapter fixture",
        }

    def test_all_seven_adapters_are_evaluated(self):
        report = evaluate_millennium_research("eval-1", self.runner)
        self.assertEqual(len(report.problem_evaluations), 7)
        self.assertEqual(report.open_problems_evaluated, 6)
        self.assertEqual(report.historical_controls_evaluated, 1)
        self.assertEqual(report.total_candidates_generated, 14)
        validate_millennium_evaluation_report(report)

    def test_historical_control_is_not_counted_as_open_problem(self):
        report = evaluate_millennium_research("eval-2", self.runner)
        controls = [x for x in report.problem_evaluations if x.problem_class == "HISTORICAL_POSITIVE_CONTROL"]
        self.assertEqual([x.problem_id for x in controls], ["poincare-conjecture"])
        self.assertEqual(report.open_problem_count, 6)

    def test_missing_stages_are_blocked_not_assumed_passed(self):
        report = evaluate_millennium_research(
            "eval-3", lambda case, stage: {"status": "SKIPPED"}
        )
        self.assertTrue(all(x.outcome == "BLOCKED" for x in report.problem_evaluations))
        self.assertEqual(report.mean_evidence_coverage, 0.0)

    def test_candidate_and_dependency_metrics_are_aggregated(self):
        report = evaluate_millennium_research("eval-4", self.runner)
        self.assertEqual(report.total_candidates_generated, 14)
        self.assertEqual(report.total_proof_obligations, 21)
        self.assertEqual(report.total_proof_obligations_covered, 14)
        self.assertEqual(report.total_dependencies, 14)
        self.assertEqual(report.total_dependencies_resolved, 7)

    def test_stage_execution_and_verification_are_separate_metrics(self):
        report = evaluate_millennium_research("eval-5", self.runner)
        self.assertEqual(report.formal_execution_passes, 7)
        self.assertEqual(report.independent_verification_passes, 7)

    def test_acceptance_decisions_are_optional_and_case_bound(self):
        report = evaluate_millennium_research(
            "eval-6", self.runner,
            {"riemann-hypothesis": "BLOCKED"},
        )
        row = next(x for x in report.problem_evaluations if x.problem_id == "riemann-hypothesis")
        self.assertEqual(row.acceptance_decision, "BLOCKED")
        self.assertEqual(report.acceptance_blocked_count, 1)
        self.assertEqual(report.acceptance_eligible_count, 0)

    def test_unknown_or_invalid_acceptance_decision_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "unknown case"):
            evaluate_millennium_research("eval-7", self.runner, {"unknown": "BLOCKED"})
        with self.assertRaisesRegex(ValueError, "unsupported"):
            evaluate_millennium_research("eval-8", self.runner, {"riemann-hypothesis": "SOLVED"})

    def test_invalid_metric_is_rejected(self):
        def bad(case, stage):
            return {"status": "PASS", "evidence": {"candidates_generated": -1}}
        with self.assertRaisesRegex(ValueError, "non-negative"):
            evaluate_millennium_research("eval-9", bad)

    def test_metric_coverage_cannot_exceed_obligation_total(self):
        def bad(case, stage):
            return {"status": "PASS", "evidence": {
                "proof_obligations_total": 1,
                "proof_obligations_covered": 2,
            }}
        with self.assertRaisesRegex(ValueError, "cannot exceed"):
            evaluate_millennium_research("eval-10", bad)

    def test_report_tampering_is_detected(self):
        report = evaluate_millennium_research("eval-11", self.runner)
        tampered = replace(report, total_candidates_generated=999)
        with self.assertRaisesRegex(ValueError, "digest mismatch"):
            validate_millennium_evaluation_report(tampered)

    def test_proof_state_is_never_promoted(self):
        report = evaluate_millennium_research("eval-12", self.runner)
        self.assertEqual(report.proof_validity, "NOT_VERIFIED")
        self.assertEqual(report.millennium_problem_resolution, "NOT_ASSESSED")
        self.assertFalse(report.claim_state_mutated)


if __name__ == "__main__":
    unittest.main()
