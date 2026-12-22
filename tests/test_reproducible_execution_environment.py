import hashlib
import json
import unittest
from dataclasses import replace

from imia.formal_statement_registry import FormalStatementRegistry, register_statement
from imia.proof_registry import Claim, ProofRegistry
from imia.proof_search_execution import ProofSearchRequest, RunnerResult, execute_proof_search
from imia.execution_evidence_registry import CandidateExecutionBinding, ExecutionEvidenceRegistry, append_execution
from imia.lean_kernel_attestation import KernelAttestationPayload, sign_kernel_attestation
from imia.independent_kernel_replay import LeanReplayResult, replay_kernel_attestation
from imia.reproducible_execution_environment import (
    ExecutionEnvironmentManifest, EnvironmentAssessmentRegistry,
    append_environment_assessment, assess_reproducible_environment,
    sign_environment_manifest, validate_environment_assessment_registry,
)


class ReproducibleExecutionEnvironmentTests(unittest.TestCase):
    def setUp(self):
        self.secret = b"test-only-shared-secret-material-32bytes!"
        self.keys = {"runner-key": self.secret}
        self.problem = "riemann-hypothesis"
        self.source = b"theorem replay_test : True := by trivial"
        self.statement_text = "theorem replay_test : True := by trivial"
        self.source_sha = hashlib.sha256(self.source).hexdigest()
        registry = register_statement(
            FormalStatementRegistry(), problem_id=self.problem,
            statement_id="environment-test-statement", source_reference="test:source",
            source_bytes=self.source, statement_text=self.statement_text,
            assumptions=(), scope="Synthetic environment assurance test",
        )
        self.statement = registry.versions[0]
        proofs = ProofRegistry(claims=[Claim(
            id="claim-1", statement=self.statement_text, provenance=(self.problem,)
        )])
        request = ProofSearchRequest(
            candidate_id="candidate-1", problem_id=self.problem,
            statement=self.statement_text, source_sha256=self.source_sha,
            runner_profile="original-profile", lean_version="4.12.0",
        )
        execution = execute_proof_search(
            request, lambda _: RunnerResult("runner-original", 0, "ok", "")
        )
        binding = CandidateExecutionBinding(
            "candidate-1", "claim-1", self.problem, self.statement_text, self.source_sha
        )
        self.entry = append_execution(
            ExecutionEvidenceRegistry(), proofs, binding, execution
        ).entries[0]
        self.payload = KernelAttestationPayload(
            attestation_id="att-env-1", key_id="runner-key",
            runner_id="runner-original", runner_profile="original-profile",
            candidate_id="candidate-1", problem_id=self.problem,
            statement_id=self.statement.statement_id, statement_version=1,
            statement_sha256=self.statement.statement_text_sha256,
            source_sha256=self.source_sha,
            execution_result_sha256=self.entry.execution.result_sha256,
            lean_version="4.12.0", kernel_version="Lean 4.12.0",
            kernel_binary_sha256="a" * 64, project_manifest_sha256="b" * 64,
            kernel_outcome="KERNEL_ACCEPTED", kernel_returncode=0,
            issued_at_utc="2026-12-22T12:00:00Z", nonce="nonce-env-1",
        )
        self.attestation = sign_kernel_attestation(self.payload, self.secret)
        replay_result = LeanReplayResult(
            replay_runner_id="runner-replay", environment_id="env-replay",
            lean_version="4.12.0", kernel_version="Lean 4.12.0",
            kernel_binary_sha256="a" * 64, project_manifest_sha256="b" * 64,
            theorem_name="replay_test",
            statement_sha256=self.statement.statement_text_sha256,
            source_sha256=self.source_sha, kernel_outcome="KERNEL_ACCEPTED",
            returncode=0,
        )
        self.replay = replay_kernel_attestation(
            replay_id="replay-env-1", artifact=self.source, statement=self.statement,
            execution_entry=self.entry, original_attestation=self.attestation,
            trusted_keys=self.keys, runner=lambda *_: replay_result,
        )
        self.manifest = ExecutionEnvironmentManifest(
            manifest_id="manifest-1", runner_id="runner-replay",
            environment_id="env-replay", operating_system="Linux",
            operating_system_version="6.8", architecture="x86_64",
            lean_version="4.12.0", kernel_version="Lean 4.12.0",
            kernel_binary_sha256="a" * 64, project_manifest_sha256="b" * 64,
            dependency_lock_sha256="c" * 64, source_sha256=self.source_sha,
            statement_sha256=self.statement.statement_text_sha256,
            container_image_digest="sha256:" + "d" * 64,
            build_provenance_sha256="e" * 64,
        )

    def assess(self, manifest=None, signature=None, keys=None):
        signed = sign_environment_manifest(
            self.manifest if manifest is None else manifest,
            key_id="runner-key", shared_secret=self.secret,
        )
        if signature is not None:
            signed = replace(signed, signature_hmac_sha256=signature)
        return assess_reproducible_environment(
            signed, trusted_keys=self.keys if keys is None else keys,
            original_attestation=self.attestation, replay=self.replay,
        )

    def test_signed_matching_environment_is_attested(self):
        record = self.assess()
        self.assertEqual(record.status, "ENVIRONMENT_ATTESTED")
        self.assertTrue(record.authenticated)
        self.assertEqual(record.proof_validity, "NOT_VERIFIED")
        self.assertFalse(record.claim_state_mutated)

    def test_tampered_signature_is_unauthenticated(self):
        record = self.assess(signature="0" * 64)
        self.assertEqual(record.status, "ENVIRONMENT_UNAUTHENTICATED")

    def test_unknown_key_is_unauthenticated(self):
        record = self.assess(keys={})
        self.assertEqual(record.status, "ENVIRONMENT_UNAUTHENTICATED")

    def test_manifest_runner_must_match_replay_runner(self):
        record = self.assess(replace(self.manifest, runner_id="other-runner"))
        self.assertEqual(record.status, "ENVIRONMENT_MISMATCH")

    def test_manifest_environment_must_match_replay(self):
        record = self.assess(replace(self.manifest, environment_id="other-env"))
        self.assertEqual(record.status, "ENVIRONMENT_MISMATCH")

    def test_replay_runner_must_differ_from_original(self):
        record = self.assess(replace(self.manifest, runner_id="runner-original"))
        self.assertEqual(record.status, "ENVIRONMENT_MISMATCH")

    def test_lean_version_must_match(self):
        record = self.assess(replace(self.manifest, lean_version="4.13.0"))
        self.assertEqual(record.status, "ENVIRONMENT_MISMATCH")

    def test_kernel_digest_must_match(self):
        record = self.assess(replace(self.manifest, kernel_binary_sha256="f" * 64))
        self.assertEqual(record.status, "ENVIRONMENT_MISMATCH")

    def test_project_manifest_digest_must_match(self):
        record = self.assess(replace(self.manifest, project_manifest_sha256="f" * 64))
        self.assertEqual(record.status, "ENVIRONMENT_MISMATCH")

    def test_source_digest_must_match(self):
        record = self.assess(replace(self.manifest, source_sha256="f" * 64))
        self.assertEqual(record.status, "ENVIRONMENT_MISMATCH")

    def test_invalid_dependency_lock_digest_rejected(self):
        with self.assertRaisesRegex(ValueError, "dependency_lock_sha256"):
            replace(self.manifest, dependency_lock_sha256="bad").validate()

    def test_invalid_container_digest_rejected(self):
        with self.assertRaisesRegex(ValueError, "container_image_digest"):
            replace(self.manifest, container_image_digest="latest").validate()

    def test_measurement_origin_cannot_claim_independent_measurement(self):
        with self.assertRaisesRegex(ValueError, "RUNNER_DECLARED"):
            replace(self.manifest, measurement_origin="HARDWARE_ATTESTED").validate()

    def test_unconfirmed_replay_blocks_environment_acceptance(self):
        replay_fields = self.replay.__dict__.copy()
        replay_fields["status"] = "REPLAY_MISMATCH"
        replay_fields.pop("result_sha256")
        replay_fields["reasons"] = list(replay_fields["reasons"])
        replay_digest = hashlib.sha256(json.dumps(
            replay_fields, sort_keys=True, separators=(",", ":"),
            ensure_ascii=False,
        ).encode("utf-8")).hexdigest()
        replay = replace(
            self.replay, status="REPLAY_MISMATCH", result_sha256=replay_digest
        )
        signed = sign_environment_manifest(
            self.manifest, key_id="runner-key", shared_secret=self.secret
        )
        record = assess_reproducible_environment(
            signed, trusted_keys=self.keys, original_attestation=self.attestation,
            replay=replay,
        )
        self.assertEqual(record.status, "ENVIRONMENT_MISMATCH")

    def test_append_only_registry_and_digest_validation(self):
        record = self.assess()
        registry = append_environment_assessment(EnvironmentAssessmentRegistry(), record)
        validate_environment_assessment_registry(registry)
        self.assertEqual(len(registry.records), 1)

    def test_registry_rejects_duplicate_and_tampering(self):
        record = self.assess()
        registry = append_environment_assessment(EnvironmentAssessmentRegistry(), record)
        with self.assertRaisesRegex(ValueError, "duplicate"):
            append_environment_assessment(registry, record)
        with self.assertRaisesRegex(ValueError, "digest"):
            validate_environment_assessment_registry(EnvironmentAssessmentRegistry(
                (replace(record, manifest_id="forged"),)
            ))


if __name__ == "__main__":
    unittest.main()
