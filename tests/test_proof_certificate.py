import hashlib
import unittest

from imia.execution_evidence_registry import CandidateExecutionBinding, ExecutionEvidenceRegistry, append_execution
from imia.independent_proof_verification import create_verification_attestation
from imia.proof_certificate import certificate_to_dict, create_proof_certificate, validate_proof_certificate
from imia.proof_registry import Claim, ProofRegistry
from imia.proof_search_execution import ProofSearchRequest, RunnerResult, execute_proof_search

CANDIDATE = "candidate-144"
PROBLEM = "problem-144"
CLAIM_ID = PROBLEM + ":theorem"
STATEMENT = "theorem identity : True := trivial"
THEOREM = "identity"
ARTIFACT = b"theorem identity : True := by trivial\n"
SOURCE = hashlib.sha256(ARTIFACT).hexdigest()


def fixture():
    proof = ProofRegistry(claims=[Claim(CLAIM_ID, STATEMENT, provenance=(PROBLEM,))])
    binding = CandidateExecutionBinding(CANDIDATE, CLAIM_ID, PROBLEM, STATEMENT, SOURCE)
    request = ProofSearchRequest(
        candidate_id=CANDIDATE, problem_id=PROBLEM, statement=STATEMENT,
        source_sha256=SOURCE, runner_profile="lean4-pinned", lean_version="v4.12.0",
    )
    execution = execute_proof_search(request, lambda _: RunnerResult("runner-1", 0, "success", ""))
    registry = append_execution(ExecutionEvidenceRegistry(), proof, binding, execution)
    attestations = [
        create_verification_attestation(
            attestation_id="att-a", candidate_id=CANDIDATE,
            execution_result_sha256=execution.result_sha256,
            statement_sha256=execution.statement_sha256, source_sha256=SOURCE,
            theorem_name=THEOREM, verifier_id="verifier-a",
            checker_profile="profile-a", check_status="PASS",
        ),
        create_verification_attestation(
            attestation_id="att-b", candidate_id=CANDIDATE,
            execution_result_sha256=execution.result_sha256,
            statement_sha256=execution.statement_sha256, source_sha256=SOURCE,
            theorem_name=THEOREM, verifier_id="verifier-b",
            checker_profile="profile-b", check_status="PASS",
        ),
    ]
    return proof, registry, execution, attestations


class ProofCertificateTests(unittest.TestCase):
    def test_create_and_validate_reproducible_certificate(self):
        proof, registry, execution, attestations = fixture()
        before = proof.to_dict()
        cert = create_proof_certificate(registry, CANDIDATE, THEOREM, STATEMENT, ARTIFACT, attestations)
        validate_proof_certificate(cert, registry, ARTIFACT, attestations)
        self.assertEqual(cert.artifact_sha256, SOURCE)
        self.assertEqual(cert.execution_result_sha256, execution.result_sha256)
        self.assertEqual(cert.verification_status, "VERIFIED")
        self.assertEqual(cert.proof_validity, "NOT_VERIFIED")
        self.assertEqual(proof.to_dict(), before)
        self.assertEqual(certificate_to_dict(cert)["result_sha256"], cert.result_sha256)

    def test_artifact_mismatch_blocks_creation(self):
        _, registry, _, attestations = fixture()
        with self.assertRaises(ValueError):
            create_proof_certificate(registry, CANDIDATE, THEOREM, STATEMENT, b"tampered", attestations)

    def test_statement_mismatch_blocks_creation(self):
        _, registry, _, attestations = fixture()
        with self.assertRaises(ValueError):
            create_proof_certificate(registry, CANDIDATE, THEOREM, "different theorem", ARTIFACT, attestations)

    def test_insufficient_verification_blocks_creation(self):
        _, registry, _, attestations = fixture()
        with self.assertRaises(ValueError):
            create_proof_certificate(registry, CANDIDATE, THEOREM, STATEMENT, ARTIFACT, attestations[:1])

    def test_certificate_tampering_is_detected(self):
        _, registry, _, attestations = fixture()
        cert = create_proof_certificate(registry, CANDIDATE, THEOREM, STATEMENT, ARTIFACT, attestations)
        tampered = type(cert)(**{**cert.__dict__, "theorem_name": "changed"})
        with self.assertRaises(ValueError):
            certificate_to_dict(tampered)

    def test_artifact_change_after_creation_is_detected(self):
        _, registry, _, attestations = fixture()
        cert = create_proof_certificate(registry, CANDIDATE, THEOREM, STATEMENT, ARTIFACT, attestations)
        with self.assertRaises(ValueError):
            validate_proof_certificate(cert, registry, b"changed", attestations)

    def test_missing_checker_attestation_is_detected(self):
        _, registry, _, attestations = fixture()
        cert = create_proof_certificate(registry, CANDIDATE, THEOREM, STATEMENT, ARTIFACT, attestations)
        with self.assertRaises(ValueError):
            validate_proof_certificate(cert, registry, ARTIFACT, attestations[:1])

    def test_certificate_cannot_claim_proof_validity(self):
        _, registry, _, attestations = fixture()
        cert = create_proof_certificate(registry, CANDIDATE, THEOREM, STATEMENT, ARTIFACT, attestations)
        tampered = type(cert)(**{**cert.__dict__, "proof_validity": "PROVED"})
        with self.assertRaises(ValueError):
            validate_proof_certificate(tampered, registry, ARTIFACT, attestations)


if __name__ == "__main__":
    unittest.main()
