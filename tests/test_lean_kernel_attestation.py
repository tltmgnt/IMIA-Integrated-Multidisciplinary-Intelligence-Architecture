import hashlib
import unittest
from dataclasses import replace

from imia.execution_evidence_registry import (
    CandidateExecutionBinding, ExecutionEvidenceRegistry, append_execution,
)
from imia.formal_statement_registry import FormalStatementRegistry, register_statement
from imia.proof_registry import Claim, ProofRegistry
from imia.proof_search_execution import ProofSearchRequest, RunnerResult, execute_proof_search
from imia.lean_kernel_attestation import (
    KernelAttestationPayload, KernelAttestationRegistry,
    append_kernel_attestation, assess_kernel_attestation,
    sign_kernel_attestation, validate_kernel_attestation_registry,
)


class LeanKernelAttestationTests(unittest.TestCase):
    def setUp(self):
        self.secret = b"test-only-shared-secret-material-32bytes!"
        self.keys = {"runner-key-1": self.secret}
        self.problem = "riemann-hypothesis"
        self.statement_text = "Synthetic theorem statement for attestation tests."
        self.source = b"theorem synthetic_test : True := by trivial"
        self.source_digest = hashlib.sha256(self.source).hexdigest()
        self.statements = register_statement(
            FormalStatementRegistry(), problem_id=self.problem,
            statement_id="rh-attestation-test", source_reference="synthetic:test",
            source_bytes=self.source, statement_text=self.statement_text,
            assumptions=(), scope="Synthetic tests only",
        )
        self.statement = self.statements.versions[0]
        self.proofs = ProofRegistry(claims=[
            Claim(id=self.problem + ":claim-1", statement=self.statement_text,
                  provenance=(self.problem,))
        ])
        request = ProofSearchRequest(
            candidate_id="candidate-1", problem_id=self.problem,
            statement=self.statement_text, source_sha256=self.source_digest,
            runner_profile="trusted-lean-runner", lean_version="4.12.0",
            timeout_seconds=30, max_output_bytes=2048,
        )
        execution = execute_proof_search(
            request, lambda _: RunnerResult(
                runner_id="runner-01", returncode=0, stdout="runner completed"
            )
        )
        binding = CandidateExecutionBinding(
            candidate_id="candidate-1", claim_id=self.problem + ":claim-1",
            problem_id=self.problem, statement=self.statement_text,
            source_sha256=self.source_digest,
        )
        self.execution_registry = append_execution(
            ExecutionEvidenceRegistry(), self.proofs, binding, execution
        )
        self.entry = self.execution_registry.entries[0]
        self.payload = KernelAttestationPayload(
            attestation_id="attest-001", key_id="runner-key-1",
            runner_id="runner-01", runner_profile="trusted-lean-runner",
            candidate_id="candidate-1", problem_id=self.problem,
            statement_id=self.statement.statement_id, statement_version=1,
            statement_sha256=self.statement.statement_text_sha256,
            source_sha256=self.source_digest,
            execution_result_sha256=self.entry.execution.result_sha256,
            lean_version="4.12.0", kernel_version="Lean 4.12.0",
            kernel_binary_sha256="1" * 64, project_manifest_sha256="2" * 64,
            kernel_outcome="KERNEL_ACCEPTED", kernel_returncode=0,
            issued_at_utc="2026-12-22T12:00:00Z", nonce="nonce-unique-001",
        )

    def signed(self, payload=None, secret=None):
        return sign_kernel_attestation(payload or self.payload, secret or self.secret)

    def assess(self, attestation, keys=None):
        return assess_kernel_attestation(
            attestation, statement=self.statement, execution_entry=self.entry,
            trusted_keys=keys or self.keys,
        )

    def test_trusted_signature_and_exact_binding_are_accepted(self):
        result = self.assess(self.signed())
        self.assertEqual(result.status, "AUTHENTICATED_KERNEL_ACCEPTED")
        self.assertTrue(result.authenticated)
        self.assertEqual(result.proof_validity, "NOT_VERIFIED")
        self.assertFalse(result.claim_state_mutated)

    def test_wrong_key_is_unauthenticated(self):
        result = self.assess(self.signed(), {"runner-key-1": b"x" * 32})
        self.assertEqual(result.status, "UNAUTHENTICATED")

    def test_unknown_key_id_is_unauthenticated(self):
        result = self.assess(self.signed(), {"other-key": self.secret})
        self.assertEqual(result.status, "UNAUTHENTICATED")

    def test_modified_payload_invalidates_signature(self):
        signed = self.signed()
        tampered = replace(signed, payload=replace(signed.payload, kernel_version="forged"))
        self.assertEqual(self.assess(tampered).status, "UNAUTHENTICATED")

    def test_statement_identity_mismatch_is_blocked(self):
        payload = replace(self.payload, statement_id="other-statement")
        self.assertEqual(self.assess(self.signed(payload)).status, "BINDING_MISMATCH")

    def test_source_digest_mismatch_is_blocked(self):
        payload = replace(self.payload, source_sha256="3" * 64)
        self.assertEqual(self.assess(self.signed(payload)).status, "BINDING_MISMATCH")

    def test_kernel_rejection_is_authenticated_but_not_accepted(self):
        payload = replace(self.payload, kernel_outcome="KERNEL_REJECTED", kernel_returncode=1)
        result = self.assess(self.signed(payload))
        self.assertEqual(result.status, "AUTHENTICATED_KERNEL_REJECTED")
        self.assertTrue(result.authenticated)

    def test_kernel_error_is_not_accepted(self):
        payload = replace(self.payload, kernel_outcome="KERNEL_ERROR", kernel_returncode=2)
        self.assertEqual(self.assess(self.signed(payload)).status, "AUTHENTICATED_KERNEL_ERROR")

    def test_append_only_registry_rejects_replayed_nonce(self):
        attestation = self.signed()
        assessment = self.assess(attestation)
        registry = append_kernel_attestation(
            KernelAttestationRegistry(), attestation, statement=self.statement,
            execution_entry=self.entry, trusted_keys=self.keys,
        )
        with self.assertRaisesRegex(ValueError, "replayed"):
            second = self.signed(replace(self.payload, attestation_id="attest-002"))
            append_kernel_attestation(
                registry, second, statement=self.statement,
                execution_entry=self.entry, trusted_keys=self.keys,
            )
        validate_kernel_attestation_registry(registry)

    def test_registry_rejects_duplicate_attestation_id(self):
        attestation = self.signed()
        assessment = self.assess(attestation)
        registry = append_kernel_attestation(
            KernelAttestationRegistry(), attestation, statement=self.statement,
            execution_entry=self.entry, trusted_keys=self.keys,
        )
        with self.assertRaisesRegex(ValueError, "duplicate"):
            append_kernel_attestation(
                registry, attestation, statement=self.statement,
                execution_entry=self.entry, trusted_keys=self.keys,
            )

    def test_unauthenticated_attestation_cannot_be_registered(self):
        attestation = self.signed()
        assessment = self.assess(attestation, {"runner-key-1": b"z" * 32})
        with self.assertRaisesRegex(ValueError, "only authenticated"):
            append_kernel_attestation(
                KernelAttestationRegistry(), attestation, statement=self.statement,
                execution_entry=self.entry, trusted_keys={"runner-key-1": b"z" * 32},
            )

    def test_short_signing_secret_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "32 bytes"):
            sign_kernel_attestation(self.payload, b"short")

    def test_non_utc_timestamp_is_rejected(self):
        payload = replace(self.payload, issued_at_utc="2026-12-22T12:00:00+02:00")
        with self.assertRaisesRegex(ValueError, "UTC"):
            sign_kernel_attestation(payload, self.secret)

    def test_claim_status_is_never_mutated(self):
        before = self.proofs.to_dict()
        attestation = self.signed()
        self.assess(attestation)
        self.assertEqual(self.proofs.to_dict(), before)

    def test_invalid_kernel_outcome_is_rejected(self):
        payload = replace(self.payload, kernel_outcome="PROOF_SOLVED")
        with self.assertRaisesRegex(ValueError, "kernel outcome"):
            sign_kernel_attestation(payload, self.secret)


if __name__ == "__main__":
    unittest.main()
