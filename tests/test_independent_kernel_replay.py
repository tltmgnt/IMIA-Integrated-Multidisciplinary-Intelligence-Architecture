import hashlib
import unittest
from dataclasses import replace

from imia.formal_statement_registry import FormalStatementRegistry, register_statement
from imia.proof_registry import Claim, ProofRegistry
from imia.proof_search_execution import ProofSearchRequest, RunnerResult, execute_proof_search
from imia.execution_evidence_registry import CandidateExecutionBinding, ExecutionEvidenceRegistry, append_execution
from imia.lean_kernel_attestation import KernelAttestationPayload, sign_kernel_attestation
from imia.independent_kernel_replay import (
    IndependentReplayRegistry, LeanReplayResult, append_independent_replay,
    replay_kernel_attestation, validate_independent_replay_registry,
)


class IndependentKernelReplayTests(unittest.TestCase):
    def setUp(self):
        self.secret = b"test-only-shared-secret-material-32bytes!"
        self.keys = {"key-1": self.secret}
        self.problem = "synthetic-problem"
        self.text = "theorem replay_test : True := by trivial"
        self.source = b"theorem replay_test : True := by trivial"
        self.source_sha = hashlib.sha256(self.source).hexdigest()
        registry = register_statement(
            FormalStatementRegistry(), problem_id=self.problem,
            statement_id="synthetic-statement", source_reference="test:source",
            source_bytes=self.source, statement_text=self.text, assumptions=(),
            scope="Synthetic replay test",
        )
        self.statement = registry.versions[0]
        proofs = ProofRegistry(claims=[Claim(
            id="claim-1", statement=self.text, provenance=(self.problem,)
        )])
        request = ProofSearchRequest(
            candidate_id="candidate-1", problem_id=self.problem, statement=self.text,
            source_sha256=self.source_sha, runner_profile="runner-profile",
            lean_version="4.12.0",
        )
        execution = execute_proof_search(
            request, lambda _: RunnerResult("runner-original", 0, "ok", "")
        )
        binding = CandidateExecutionBinding(
            "candidate-1", "claim-1", self.problem, self.text, self.source_sha
        )
        self.entry = append_execution(
            ExecutionEvidenceRegistry(), proofs, binding, execution
        ).entries[0]
        self.payload = KernelAttestationPayload(
            attestation_id="att-1", key_id="key-1", runner_id="runner-original",
            runner_profile="runner-profile", candidate_id="candidate-1",
            problem_id=self.problem, statement_id=self.statement.statement_id,
            statement_version=1, statement_sha256=self.statement.statement_text_sha256,
            source_sha256=self.source_sha,
            execution_result_sha256=self.entry.execution.result_sha256,
            lean_version="4.12.0", kernel_version="Lean 4.12.0",
            kernel_binary_sha256="a" * 64, project_manifest_sha256="b" * 64,
            kernel_outcome="KERNEL_ACCEPTED", kernel_returncode=0,
            issued_at_utc="2026-12-22T12:00:00Z", nonce="nonce-1",
        )
        self.attestation = sign_kernel_attestation(self.payload, self.secret)

    def replay_result(self, **changes):
        values = dict(
            replay_runner_id="runner-independent", environment_id="isolated-env-2",
            lean_version="4.12.0", kernel_version="Lean 4.12.0",
            kernel_binary_sha256="a" * 64, project_manifest_sha256="b" * 64,
            theorem_name="replay_test",
            statement_sha256=self.statement.statement_text_sha256,
            source_sha256=self.source_sha, kernel_outcome="KERNEL_ACCEPTED",
            returncode=0, timed_out=False,
        )
        values.update(changes)
        return LeanReplayResult(**values)

    def run_replay(self, result=None, artifact=None, attestation=None):
        return replay_kernel_attestation(
            replay_id="replay-1", artifact=self.source if artifact is None else artifact,
            statement=self.statement, execution_entry=self.entry,
            original_attestation=self.attestation if attestation is None else attestation,
            trusted_keys=self.keys, runner=lambda _bytes, _statement: result or self.replay_result(),
        )

    def test_exact_independent_replay_is_confirmed(self):
        record = self.run_replay()
        self.assertEqual(record.status, "INDEPENDENT_REPLAY_CONFIRMED")
        self.assertEqual(record.proof_validity, "NOT_VERIFIED")
        self.assertFalse(record.claim_state_mutated)

    def test_source_bytes_must_match_registered_digest(self):
        with self.assertRaisesRegex(ValueError, "source digest"):
            self.run_replay(artifact=b"changed source")

    def test_original_attestation_must_be_authenticated(self):
        with self.assertRaisesRegex(ValueError, "authenticated"):
            self.run_replay(attestation=replace(
                self.attestation, signature_hmac_sha256="0" * 64
            ))

    def test_same_runner_is_not_independent(self):
        record = self.run_replay(self.replay_result(replay_runner_id="runner-original"))
        self.assertEqual(record.status, "REPLAY_MISMATCH")

    def test_different_lean_version_is_mismatch(self):
        record = self.run_replay(self.replay_result(lean_version="4.13.0"))
        self.assertEqual(record.status, "REPLAY_MISMATCH")

    def test_different_kernel_digest_is_mismatch(self):
        record = self.run_replay(self.replay_result(kernel_binary_sha256="c" * 64))
        self.assertEqual(record.status, "REPLAY_MISMATCH")

    def test_different_project_manifest_is_mismatch(self):
        record = self.run_replay(self.replay_result(project_manifest_sha256="c" * 64))
        self.assertEqual(record.status, "REPLAY_MISMATCH")

    def test_different_statement_digest_is_mismatch(self):
        record = self.run_replay(self.replay_result(statement_sha256="c" * 64))
        self.assertEqual(record.status, "REPLAY_MISMATCH")

    def test_kernel_rejection_is_recorded(self):
        record = self.run_replay(self.replay_result(
            kernel_outcome="KERNEL_REJECTED", returncode=1
        ))
        self.assertEqual(record.status, "REPLAY_MISMATCH")

    def test_timeout_is_inconclusive(self):
        record = self.run_replay(self.replay_result(timed_out=True, returncode=None))
        self.assertEqual(record.status, "REPLAY_INCONCLUSIVE")

    def test_runner_exception_is_inconclusive(self):
        record = replay_kernel_attestation(
            replay_id="replay-1", artifact=self.source, statement=self.statement,
            execution_entry=self.entry, original_attestation=self.attestation,
            trusted_keys=self.keys,
            runner=lambda *_: (_ for _ in ()).throw(RuntimeError("private detail")),
        )
        self.assertEqual(record.status, "REPLAY_INCONCLUSIVE")

    def test_registry_appends_and_revalidates(self):
        record = self.run_replay()
        registry = append_independent_replay(IndependentReplayRegistry(), record)
        validate_independent_replay_registry(registry)
        self.assertEqual(len(registry.records), 1)

    def test_registry_rejects_duplicate_replay_id(self):
        record = self.run_replay()
        registry = append_independent_replay(IndependentReplayRegistry(), record)
        with self.assertRaisesRegex(ValueError, "duplicate"):
            append_independent_replay(registry, record)

    def test_registry_detects_tampered_record_digest(self):
        record = self.run_replay()
        tampered = replace(record, environment_id="forged-env")
        with self.assertRaisesRegex(ValueError, "digest"):
            validate_independent_replay_registry(
                IndependentReplayRegistry((tampered,))
            )


if __name__ == "__main__":
    unittest.main()
