import hashlib
import unittest

from imia.execution_evidence_registry import CandidateExecutionBinding, ExecutionEvidenceRegistry, append_execution
from imia.independent_proof_verification import create_verification_attestation
from imia.proof_certificate import create_proof_certificate
from imia.proof_integrity_gate import assess_formal_proof_integrity
from imia.proof_registry import (
    Claim, FormalCheckEvidence, ProofRegistry, TheoremClaimTraceability,
)
from imia.proof_search_execution import ProofSearchRequest, RunnerResult, execute_proof_search

CANDIDATE = "candidate-145"
PROBLEM = "problem-145"
CLAIM = PROBLEM + ":theorem"
STATEMENT = "theorem identity : True := trivial"
THEOREM = "identity"
ARTIFACT = b"theorem identity : True := by trivial\n"
SOURCE = hashlib.sha256(ARTIFACT).hexdigest()


def fixture(complete=True):
    proof = ProofRegistry(claims=[Claim(CLAIM, STATEMENT, provenance=(PROBLEM,))])
    binding = CandidateExecutionBinding(CANDIDATE, CLAIM, PROBLEM, STATEMENT, SOURCE)
    request = ProofSearchRequest(
        candidate_id=CANDIDATE, problem_id=PROBLEM, statement=STATEMENT,
        source_sha256=SOURCE, runner_profile="lean4-pinned", lean_version="v4.12.0",
    )
    execution = execute_proof_search(request, lambda _: RunnerResult("runner-145", 0, "ok", ""))
    registry = append_execution(ExecutionEvidenceRegistry(), proof, binding, execution)
    attestations = [
        create_verification_attestation(
            attestation_id="att-145-a", candidate_id=CANDIDATE,
            execution_result_sha256=execution.result_sha256,
            statement_sha256=execution.statement_sha256, source_sha256=SOURCE,
            theorem_name=THEOREM, verifier_id="verifier-a",
            checker_profile="profile-a", check_status="PASS",
        ),
        create_verification_attestation(
            attestation_id="att-145-b", candidate_id=CANDIDATE,
            execution_result_sha256=execution.result_sha256,
            statement_sha256=execution.statement_sha256, source_sha256=SOURCE,
            theorem_name=THEOREM, verifier_id="verifier-b",
            checker_profile="profile-b", check_status="PASS",
        ),
    ]
    certificate = create_proof_certificate(
        registry, CANDIDATE, THEOREM, STATEMENT, ARTIFACT, attestations
    )
    check_record = {
        "certificate_sha256": certificate.result_sha256,
        "execution_result_sha256": execution.result_sha256,
        "statement_sha256": execution.statement_sha256,
        "source_sha256": SOURCE,
        "axiom_audit_complete": complete,
        "reachable_obligations_audited": complete,
        "dependency_graph_complete": complete,
        "unresolved_dependencies": [],
        "audited_axioms": [],
    }
    check = FormalCheckEvidence(
        "formal-145", CLAIM, THEOREM, "FORMAL_CHECK_PASSED",
        certificate.artifact_sha256, check_record,
    )
    review = TheoremClaimTraceability(
        "trace-145", CLAIM, check.id, "APPROVED", True,
        "reviewer-1", "review-record-1", "Exact theorem-to-claim identity mapping.",
        (), certificate.artifact_sha256,
    )
    proof.formal_checks.append(check)
    proof.traceability_reviews.append(review)
    return proof, registry, attestations, certificate


class ProofIntegrityGateTests(unittest.TestCase):
    def test_complete_evidence_is_eligible_not_proved(self):
        proof, registry, attestations, cert = fixture()
        before = proof.to_dict()
        result = assess_formal_proof_integrity(cert, registry, proof, ARTIFACT, attestations)
        self.assertEqual(result.decision, "ELIGIBLE_FOR_FINAL_REVIEW")
        self.assertEqual(result.proof_validity, "NOT_VERIFIED")
        self.assertFalse(result.claim_state_mutated)
        self.assertEqual(proof.to_dict(), before)

    def test_missing_formal_axiom_audit_blocks(self):
        proof, registry, attestations, cert = fixture(complete=False)
        result = assess_formal_proof_integrity(cert, registry, proof, ARTIFACT, attestations)
        self.assertEqual(result.decision, "BLOCKED")
        self.assertTrue(any("axiom audit" in reason for reason in result.reasons))

    def test_missing_traceability_blocks(self):
        proof, registry, attestations, cert = fixture()
        proof.traceability_reviews.clear()
        result = assess_formal_proof_integrity(cert, registry, proof, ARTIFACT, attestations)
        self.assertEqual(result.decision, "BLOCKED")

    def test_assumption_not_accounted_blocks(self):
        proof, registry, attestations, cert = fixture()
        from imia.proof_registry import Assumption
        proof.assumptions.append(Assumption("assumption-1", "A declared assumption"))
        result = assess_formal_proof_integrity(cert, registry, proof, ARTIFACT, attestations)
        self.assertEqual(result.decision, "BLOCKED")

    def test_unapproved_axiom_blocks(self):
        proof, registry, attestations, cert = fixture()
        record = dict(proof.formal_checks[0].record)
        record["audited_axioms"] = ["Classical.choice"]
        proof.formal_checks[0] = FormalCheckEvidence(
            "formal-145", CLAIM, THEOREM, "FORMAL_CHECK_PASSED",
            cert.artifact_sha256, record,
        )
        result = assess_formal_proof_integrity(cert, registry, proof, ARTIFACT, attestations)
        self.assertEqual(result.decision, "BLOCKED")

    def test_certificate_mismatch_blocks(self):
        proof, registry, attestations, cert = fixture()
        result = assess_formal_proof_integrity(cert, registry, proof, ARTIFACT + b"x", attestations)
        self.assertEqual(result.decision, "BLOCKED")

    def test_dependency_cycle_blocks(self):
        from imia.proof_registry import Assumption, Dependency
        proof, registry, attestations, cert = fixture()
        proof.assumptions.extend([
            Assumption("a-1", "assumption one"),
            Assumption("a-2", "assumption two"),
        ])
        proof.traceability_reviews[0] = TheoremClaimTraceability(
            "trace-145", CLAIM, "formal-145", "APPROVED", True,
            "reviewer-1", "review-record-1", "Mapping checked.",
            ("a-1", "a-2"), cert.artifact_sha256,
        )
        proof.dependencies.extend([
            Dependency("a-1", "a-2"), Dependency("a-2", "a-1"),
        ])
        result = assess_formal_proof_integrity(cert, registry, proof, ARTIFACT, attestations)
        self.assertEqual(result.decision, "BLOCKED")
        self.assertTrue(any("cycle" in reason for reason in result.reasons))


if __name__ == "__main__":
    unittest.main()
