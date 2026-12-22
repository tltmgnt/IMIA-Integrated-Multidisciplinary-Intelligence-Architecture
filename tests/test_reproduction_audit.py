import unittest
from dataclasses import replace

from imia.reproduction_audit import (
    EnvironmentFingerprint, audit_reproductions, create_reproduction_run,
    validate_reproduction_report,
)


class ReproductionAuditTests(unittest.TestCase):
    def setUp(self):
        self.fingerprint = EnvironmentFingerprint(
            source_sha256="a" * 64,
            toolchain={"lean": "4.12.0", "python": "3.12.1"},
            dependencies={"mathlib": "v4.12.0"},
            platform="linux", architecture="x86_64",
        )

    def run_record(self, run_id, env, runner, *, fingerprint=None,
                   result=None, evidence=None):
        return create_reproduction_run(
            run_id=run_id, case_id="nat-zero-add", environment_id=env,
            runner_id=runner, fingerprint=fingerprint or self.fingerprint,
            outcome="COMPLETED_WITH_EVIDENCE",
            result={"status": "PASS"} if result is None else result,
            evidence={"artifact": "proof.lean"} if evidence is None else evidence,
        )

    def test_two_independent_matching_runs_reproduce(self):
        baseline = self.run_record("base", "env-base", "runner-base")
        runs = [self.run_record("r1", "env-1", "runner-1"),
                self.run_record("r2", "env-2", "runner-2")]
        report = audit_reproductions("audit-1", [baseline], runs)
        self.assertEqual(report.assessments[0].status, "REPRODUCED")
        validate_reproduction_report(report)

    def test_same_environment_is_not_independent(self):
        baseline = self.run_record("base", "env-base", "runner-base")
        run = self.run_record("r1", "env-base", "runner-other")
        report = audit_reproductions("audit-2", [baseline], [run])
        self.assertEqual(report.assessments[0].status, "INSUFFICIENT_INDEPENDENT_RUNS")

    def test_runner_identity_must_differ(self):
        baseline = self.run_record("base", "env-base", "runner-base")
        runs = [self.run_record("r1", "env-1", "runner-base"),
                self.run_record("r2", "env-2", "runner-2")]
        report = audit_reproductions("audit-3", [baseline], runs)
        self.assertNotEqual(report.assessments[0].status, "REPRODUCED")

    def test_toolchain_mismatch_is_environment_dependent(self):
        baseline = self.run_record("base", "env-base", "runner-base")
        changed = replace(self.fingerprint,
                          toolchain={"lean": "4.13.0", "python": "3.12.1"})
        runs = [self.run_record("r1", "env-1", "runner-1", fingerprint=changed),
                self.run_record("r2", "env-2", "runner-2")]
        report = audit_reproductions("audit-4", [baseline], runs)
        self.assertEqual(report.assessments[0].status, "ENVIRONMENT_DEPENDENT")
        self.assertEqual(report.environment_dependent_case_count, 1)

    def test_result_mismatch_is_non_reproducible(self):
        baseline = self.run_record("base", "env-base", "runner-base")
        runs = [self.run_record("r1", "env-1", "runner-1", result={"status": "FAIL"}),
                self.run_record("r2", "env-2", "runner-2")]
        report = audit_reproductions("audit-5", [baseline], runs)
        self.assertEqual(report.assessments[0].status, "NON_REPRODUCIBLE")

    def test_insufficient_reproductions_are_not_pass(self):
        baseline = self.run_record("base", "env-base", "runner-base")
        run = self.run_record("r1", "env-1", "runner-1")
        report = audit_reproductions("audit-6", [baseline], [run])
        self.assertEqual(report.assessments[0].status,
                         "INSUFFICIENT_MATCHING_REPRODUCTIONS")

    def test_proof_validity_promotion_rejected(self):
        baseline = self.run_record("base", "env-base", "runner-base")
        bad = replace(self.run_record("r1", "env-1", "runner-1"),
                      proof_validity="PROVED")
        with self.assertRaises(ValueError):
            audit_reproductions("audit-7", [baseline], [bad])

    def test_report_tampering_detected(self):
        baseline = self.run_record("base", "env-base", "runner-base")
        runs = [self.run_record("r1", "env-1", "runner-1"),
                self.run_record("r2", "env-2", "runner-2")]
        report = audit_reproductions("audit-8", [baseline], runs)
        tampered = replace(report, reproduced_case_count=0)
        with self.assertRaises(ValueError):
            validate_reproduction_report(tampered)

    def test_duplicate_run_ids_rejected(self):
        baseline = self.run_record("base", "env-base", "runner-base")
        duplicate = self.run_record("base", "env-1", "runner-1")
        with self.assertRaises(ValueError):
            audit_reproductions("audit-9", [baseline], [duplicate])


if __name__ == "__main__":
    unittest.main()
