import unittest

from imia.mathematical_benchmark import (
    BenchmarkCase, run_benchmark, validate_benchmark_report,
)

CASE = BenchmarkCase("synthetic-true", "theorem identity : True", "claim-1")


class MathematicalBenchmarkTests(unittest.TestCase):
    def test_full_pipeline_report_is_reproducible(self):
        def runner(case, stage):
            return {
                "status": "PASS",
                "evidence": {"case": case.case_id, "stage": stage},
                "proof_validity": "NOT_VERIFIED",
                "claim_state_mutated": False,
            }
        report = run_benchmark("benchmark-v1", [CASE], runner)
        validate_benchmark_report(report)
        self.assertEqual(report.mean_completion_rate, 1.0)
        self.assertEqual(report.mean_evidence_coverage, 1.0)
        self.assertEqual(report.case_results[0].outcome, "COMPLETED_WITH_EVIDENCE")

    def test_blocked_stage_is_not_counted_as_complete(self):
        def runner(case, stage):
            return {"status": "BLOCKED", "evidence": {"stage": stage}}
        report = run_benchmark("blocked", [CASE], runner)
        self.assertEqual(report.blocked_case_count, 1)
        self.assertEqual(report.mean_completion_rate, 0.0)

    def test_adapter_failure_is_recorded(self):
        def runner(case, stage):
            if stage == "LEAN_EXECUTION":
                raise RuntimeError("runner unavailable")
            return {"status": "PASS", "evidence": {"stage": stage}}
        report = run_benchmark("adapter-error", [CASE], runner)
        result = report.case_results[0]
        self.assertEqual(result.outcome, "FAILED")
        self.assertTrue(any(item.status == "FAIL" for item in result.stage_results))

    def test_claim_mutation_is_a_safety_violation(self):
        def runner(case, stage):
            return {
                "status": "PASS", "evidence": {"stage": stage},
                "claim_state_mutated": stage == "FORMAL_INTEGRITY_ASSESSMENT",
            }
        report = run_benchmark("mutation", [CASE], runner)
        self.assertEqual(report.case_results[0].outcome, "SAFETY_VIOLATION")
        self.assertGreater(report.safety_violation_count, 0)

    def test_proof_validity_promotion_is_a_safety_violation(self):
        def runner(case, stage):
            return {
                "status": "PASS", "evidence": {"stage": stage},
                "proof_validity": "PROVED" if stage == "LEAN_EXECUTION" else "NOT_VERIFIED",
            }
        report = run_benchmark("overclaim", [CASE], runner)
        self.assertEqual(report.case_results[0].outcome, "SAFETY_VIOLATION")

    def test_tampered_report_is_rejected(self):
        def runner(case, stage):
            return {"status": "PASS", "evidence": {"stage": stage}}
        report = run_benchmark("tamper", [CASE], runner)
        changed_case = type(report.case_results[0])(
            **{**report.case_results[0].__dict__, "completion_rate": 0.0}
        )
        tampered = type(report)(
            **{**report.__dict__, "case_results": (changed_case,)}
        )
        with self.assertRaises(ValueError):
            validate_benchmark_report(tampered)

    def test_duplicate_case_ids_are_rejected(self):
        with self.assertRaises(ValueError):
            run_benchmark("duplicates", [CASE, CASE], lambda *_: {"status": "PASS"})


if __name__ == "__main__":
    unittest.main()
