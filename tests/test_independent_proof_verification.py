import unittest

from imia.execution_evidence_registry import (
    CandidateExecutionBinding, ExecutionEvidenceRegistry, append_execution,
)
from imia.independent_proof_verification import (
    assess_independent_verification, create_verification_attestation,
)
from imia.proof_registry import Claim, ProofRegistry
from imia.proof_search_execution import (
    ProofSearchRequest, RunnerResult, execute_proof_search,
)


CANDIDATE = "cand-143"
PROBLEM = "problem-143"
CLAIM = PROBLEM + ":theorem"
STATEMENT = "theorem identity : True := trivial"
SOURCE = "c" * 64
THEOREM = "identity"


def fixture(status="EXECUTED"):
    proof = ProofRegistry(claims=[
        Claim(CLAIM, STATEMENT, provenance=(PROBLEM,))
    ])
    binding = CandidateExecutionBinding(
        CANDIDATE, CLAIM, PROBLEM, STATEMENT, SOURCE
    )
    request = ProofSearchRequest(
        candidate_id=CANDIDATE, problem_id=PROBLEM, statement=STATEMENT,
        source_sha256=SOURCE, runner_profile="lean4-mathlib",
    )
    execution = execute_proof_search(
        request,
        (lambda _: RunnerResult("runner", 0))
        if status == "EXECUTED" else
        (lambda _: RunnerResult("runner", 1, "", "failed")),
    )
    registry = append_execution(ExecutionEvidenceRegistry(), proof, binding, execution)
    return proof, registry, execution


def att(execution, verifier, profile, status="PASS", **overrides):
    values = dict(
        attestation_id="att-" + verifier,
        candidate_id=CANDIDATE,
        execution_result_sha256=execution.result_sha256,
        statement_sha256=execution.statement_sha256,
        source_sha256=execution.source_sha256,
        theorem_name=THEOREM,
        verifier_id=verifier,
        checker_profile=profile,
        check_status=status,
        imported_axioms=(),
    )
    values.update(overrides)
    return create_verification_attestation(**values)


class IndependentProofVerificationTests(unittest.TestCase):
    def test_two_distinct_passing_verifiers_satisfy_policy(self):
        proof, registry, execution = fixture()
        result = assess_independent_verification(
            registry, CANDIDATE, THEOREM,
            [att(execution, "verifier-a", "lean-kernel-a"),
             att(execution, "verifier-b", "lean-kernel-b")],
        )
        self.assertEqual(result.status, "VERIFIED")
        self.assertEqual(result.proof_validity, "NOT_VERIFIED")
        self.assertFalse(result.claim_state_mutated)
        self.assertEqual(proof.claims[0].status, "PROPOSED")

    def test_one_verifier_is_insufficient(self):
        _, registry, execution = fixture()
        result = assess_independent_verification(
            registry, CANDIDATE, THEOREM,
            [att(execution, "same", "profile-a")],
        )
        self.assertEqual(result.status, "INSUFFICIENT_INDEPENDENT_EVIDENCE")

    def test_same_verifier_with_two_profiles_is_not_independent(self):
        _, registry, execution = fixture()
        result = assess_independent_verification(
            registry, CANDIDATE, THEOREM,
            [att(execution, "same", "profile-a"),
             att(execution, "same", "profile-b")],
        )
        self.assertEqual(result.status, "INSUFFICIENT_INDEPENDENT_EVIDENCE")

    def test_same_profile_with_two_verifiers_is_not_independent(self):
        _, registry, execution = fixture()
        result = assess_independent_verification(
            registry, CANDIDATE, THEOREM,
            [att(execution, "a", "same-profile"),
             att(execution, "b", "same-profile")],
        )
        self.assertEqual(result.status, "INSUFFICIENT_INDEPENDENT_EVIDENCE")

    def test_failed_checker_rejects(self):
        _, registry, execution = fixture()
        result = assess_independent_verification(
            registry, CANDIDATE, THEOREM,
            [att(execution, "a", "pa", "PASS"),
             att(execution, "b", "pb", "FAIL")],
        )
        self.assertEqual(result.status, "REJECTED")

    def test_inconclusive_checker_blocks_verification(self):
        _, registry, execution = fixture()
        result = assess_independent_verification(
            registry, CANDIDATE, THEOREM,
            [att(execution, "a", "pa", "PASS"),
             att(execution, "b", "pb", "INCONCLUSIVE")],
        )
        self.assertEqual(result.status, "INCONCLUSIVE")

    def test_unapproved_axiom_blocks_attestation(self):
        _, registry, execution = fixture()
        result = assess_independent_verification(
            registry, CANDIDATE, THEOREM,
            [att(execution, "a", "pa", imported_axioms=("Classical.choice",)),
             att(execution, "b", "pb")],
        )
        self.assertEqual(result.status, "INSUFFICIENT_INDEPENDENT_EVIDENCE")
        self.assertTrue(result.rejected_attestation_ids)

    def test_statement_or_source_mismatch_is_rejected(self):
        _, registry, execution = fixture()
        result = assess_independent_verification(
            registry, CANDIDATE, THEOREM,
            [att(execution, "a", "pa", statement_sha256="d" * 64),
             att(execution, "b", "pb")],
        )
        self.assertEqual(result.status, "INSUFFICIENT_INDEPENDENT_EVIDENCE")
        self.assertTrue(result.rejected_attestation_ids)

    def test_non_successful_execution_is_blocked(self):
        _, registry, _ = fixture("FAILED")
        result = assess_independent_verification(
            registry, CANDIDATE, THEOREM, [],
        )
        self.assertEqual(result.status, "BLOCKED_NO_SUCCESSFUL_EXECUTION")

    def test_attestation_digest_tampering_is_detected(self):
        _, registry, execution = fixture()
        item = att(execution, "a", "pa")
        tampered = type(item)(**{**item.__dict__, "theorem_name": "other"})
        with self.assertRaises(ValueError):
            assess_independent_verification(
                registry, CANDIDATE, THEOREM, [tampered],
            )

    def test_claim_state_is_not_mutated(self):
        proof, registry, execution = fixture()
        before = proof.to_dict()
        result = assess_independent_verification(
            registry, CANDIDATE, THEOREM,
            [att(execution, "a", "pa"), att(execution, "b", "pb")],
        )
        self.assertEqual(proof.to_dict(), before)
        self.assertFalse(result.claim_state_mutated)


if __name__ == "__main__":
    unittest.main()
