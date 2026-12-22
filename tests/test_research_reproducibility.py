"""Synthetic tests for reproducibility and external validation controls."""
import unittest

from imia.research_reproducibility import (
    ArtifactRecord, assess_reproducibility, create_registry, record_external_validation,
    record_run, register_manifest, validate_assessment, validate_registry,
)

H = "a" * 64
B = "b" * 64
C = "c" * 64
D = "d" * 64


def manifest(registry, mode="EXACT", tolerance=0.0):
    return register_manifest(registry, manifest_id="m1", task_id="t1",
        campaign_id="c1", problem_id="p1", candidate_id="cand1",
        statement_id="s1", statement_version=1, statement_sha256=H,
        source_sha256=B, input_manifest_sha256=C, code_revision="git:abc",
        environment_sha256=D, toolchain_sha256=H, dependency_lock_sha256=B,
        configuration_sha256=C, random_seed=42, comparison_mode=mode,
        numeric_tolerance=tolerance, resource_limit="cpu=60s")


def run(registry, run_id, executor, metrics=(("score", 1.0),), outcome="SUCCESS",
        env=D, artifact_sha=H):
    artifact = ArtifactRecord("result.json", "application/json", 12, artifact_sha)
    return record_run(registry, run_id=run_id, manifest_id="m1",
        executor_id=executor, environment_sha256=env, outcome=outcome,
        artifacts=(artifact,), metrics=dict(metrics), log_sha256=C)


class ReproducibilityTests(unittest.TestCase):
    def test_empty_registry_valid(self):
        validate_registry(create_registry("r1"))

    def test_manifest_exact_binding(self):
        r = manifest(create_registry("r1"))
        self.assertEqual(len(r.manifests), 1)
        validate_registry(r)

    def test_duplicate_manifest_rejected(self):
        r = manifest(create_registry("r1"))
        with self.assertRaises(ValueError):
            manifest(r)

    def test_original_without_rerun_not_reproduced(self):
        r = run(manifest(create_registry("r1")), "run0", "executor-a")
        self.assertEqual(assess_reproducibility(r, "m1", "run0").state, "NOT_REPRODUCED")

    def test_distinct_matching_rerun_reproduced(self):
        r = run(manifest(create_registry("r1")), "run0", "executor-a")
        r = run(r, "run1", "executor-b")
        assessment = assess_reproducibility(r, "m1", "run0")
        self.assertEqual(assessment.state, "REPRODUCED")
        validate_assessment(assessment)

    def test_same_executor_is_blocked(self):
        r = run(manifest(create_registry("r1")), "run0", "executor-a")
        r = run(r, "run1", "executor-a")
        self.assertEqual(assess_reproducibility(r, "m1", "run0").state, "BLOCKED")

    def test_artifact_difference_is_divergent(self):
        r = run(manifest(create_registry("r1")), "run0", "executor-a")
        r = run(r, "run1", "executor-b", artifact_sha=B)
        self.assertEqual(assess_reproducibility(r, "m1", "run0").state, "DIVERGENT")

    def test_environment_difference_is_divergent(self):
        r = run(manifest(create_registry("r1")), "run0", "executor-a")
        r = run(r, "run1", "executor-b", env=C)
        self.assertEqual(assess_reproducibility(r, "m1", "run0").state, "DIVERGENT")

    def test_numeric_tolerance_accepts_small_difference(self):
        r = run(manifest(create_registry("r1"), "NUMERIC_TOLERANCE", 0.01),
                "run0", "executor-a")
        r = run(r, "run1", "executor-b", metrics=(("score", 1.005),))
        self.assertEqual(assess_reproducibility(r, "m1", "run0").state, "REPRODUCED")

    def test_numeric_tolerance_rejects_large_difference(self):
        r = run(manifest(create_registry("r1"), "NUMERIC_TOLERANCE", 0.01),
                "run0", "executor-a")
        r = run(r, "run1", "executor-b", metrics=(("score", 1.1),))
        self.assertEqual(assess_reproducibility(r, "m1", "run0").state, "DIVERGENT")

    def test_non_success_run_is_inconclusive(self):
        r = run(manifest(create_registry("r1")), "run0", "executor-a", outcome="FAILED")
        self.assertEqual(assess_reproducibility(r, "m1", "run0").state, "INCONCLUSIVE")

    def test_external_review_requires_exact_registered_runs(self):
        r = run(manifest(create_registry("r1")), "run0", "executor-a")
        r = run(r, "run1", "executor-b")
        r = record_external_validation(r, review_id="rev1", manifest_id="m1",
            run_ids=("run0", "run1"), reviewer_id="reviewer-x",
            organization="Lab", scope="reproduction", decision="SUPPORTS",
            findings=(), evidence_sha256=C)
        self.assertEqual(len(r.reviews), 1)
        self.assertEqual(assess_reproducibility(r, "m1", "run0").review_decisions, ("SUPPORTS",))

    def test_external_review_rejects_unknown_run(self):
        r = manifest(create_registry("r1"))
        with self.assertRaises(ValueError):
            record_external_validation(r, review_id="rev1", manifest_id="m1",
                run_ids=("missing",), reviewer_id="reviewer-x",
                organization="Lab", scope="reproduction", decision="SUPPORTS",
                findings=(), evidence_sha256=C)

    def test_stale_manifest_binding_rejected(self):
        r = run(manifest(create_registry("r1")), "run0", "executor-a")
        bad = type(r)(r.registry_id, r.manifests, r.runs, r.reviews, H)
        with self.assertRaises(ValueError):
            validate_registry(bad)

    def test_proof_state_cannot_be_promoted(self):
        r = run(manifest(create_registry("r1")), "run0", "executor-a")
        a = assess_reproducibility(r, "m1", "run0")
        self.assertEqual(a.proof_validity, "NOT_VERIFIED")
        self.assertEqual(a.theorem_resolution, "NOT_ASSESSED")
        self.assertFalse(a.claim_state_mutated)


if __name__ == "__main__":
    unittest.main()
