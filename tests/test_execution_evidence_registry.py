import unittest

from imia.execution_evidence_registry import (
    CandidateExecutionBinding,
    ExecutionEvidenceRegistry,
    append_execution,
    executions_for_candidate,
    to_dict,
    validate_execution_registry,
)
from imia.proof_registry import Claim, ProofRegistry
from imia.proof_search_execution import (
    ProofSearchRequest, RunnerResult, execute_proof_search,
)


STATEMENT = "forall n : Nat, n = n"
SOURCE = "a" * 64


def setup_case(candidate_id="cand-1", claim_id="problem-1:claim"):
    claim = Claim(
        id=claim_id,
        statement=STATEMENT,
        status="PROPOSED",
        provenance=("problem-1",),
    )
    proof_registry = ProofRegistry(claims=[claim])
    binding = CandidateExecutionBinding(
        candidate_id, claim_id, "problem-1", STATEMENT, SOURCE
    )
    request = ProofSearchRequest(
        candidate_id=candidate_id,
        problem_id="problem-1",
        statement=STATEMENT,
        source_sha256=SOURCE,
        runner_profile="lean4-mathlib",
        arguments=("lake", "env", "lean", "Candidate.lean"),
        lean_version="v4.12.0",
    )
    execution = execute_proof_search(
        request, lambda _: RunnerResult("fake-runner", 0, "Build completed", "")
    )
    return proof_registry, binding, execution


class ExecutionEvidenceRegistryTests(unittest.TestCase):
    def test_append_binds_candidate_claim_statement_and_source(self):
        proof, binding, execution = setup_case()
        registry = append_execution(ExecutionEvidenceRegistry(), proof, binding, execution)
        validate_execution_registry(registry)
        entries = executions_for_candidate(registry, "cand-1")
        self.assertEqual(len(entries), 1)
        self.assertEqual(entries[0].execution.result_sha256, execution.result_sha256)

    def test_repeated_runs_are_preserved_as_history(self):
        proof, binding, first = setup_case()
        registry = append_execution(ExecutionEvidenceRegistry(), proof, binding, first)
        request = ProofSearchRequest(
            candidate_id="cand-1", problem_id="problem-1", statement=STATEMENT,
            source_sha256=SOURCE, runner_profile="lean4-mathlib",
        )
        second = execute_proof_search(
            request, lambda _: RunnerResult("fake-runner", 1, "", "type mismatch")
        )
        registry = append_execution(registry, proof, binding, second)
        history = executions_for_candidate(registry, "cand-1")
        self.assertEqual(len(history), 2)
        self.assertEqual([x.execution.status for x in history], ["EXECUTED", "FAILED"])

    def test_exact_duplicate_execution_is_rejected(self):
        proof, binding, execution = setup_case()
        registry = append_execution(ExecutionEvidenceRegistry(), proof, binding, execution)
        with self.assertRaises(ValueError):
            append_execution(registry, proof, binding, execution)

    def test_statement_mismatch_is_rejected(self):
        proof, binding, execution = setup_case()
        wrong = CandidateExecutionBinding(
            binding.candidate_id, binding.claim_id, binding.problem_id,
            "different statement", binding.source_sha256,
        )
        with self.assertRaises(ValueError):
            append_execution(ExecutionEvidenceRegistry(), proof, wrong, execution)

    def test_source_digest_mismatch_is_rejected(self):
        proof, binding, execution = setup_case()
        wrong = CandidateExecutionBinding(
            binding.candidate_id, binding.claim_id, binding.problem_id,
            binding.statement, "b" * 64,
        )
        with self.assertRaises(ValueError):
            append_execution(ExecutionEvidenceRegistry(), proof, wrong, execution)

    def test_claim_identity_must_exist_and_problem_must_be_provenanced(self):
        proof, binding, execution = setup_case()
        wrong = CandidateExecutionBinding(
            binding.candidate_id, binding.claim_id, "other-problem",
            binding.statement, binding.source_sha256,
        )
        with self.assertRaises(ValueError):
            append_execution(ExecutionEvidenceRegistry(), proof, wrong, execution)

    def test_registry_is_append_only_and_claim_state_is_unchanged(self):
        proof, binding, execution = setup_case()
        before = proof.to_dict()
        registry = append_execution(ExecutionEvidenceRegistry(), proof, binding, execution)
        self.assertEqual(proof.to_dict(), before)
        self.assertEqual(len(registry.entries), 1)
        self.assertEqual(registry.entries[0].execution.proof_validity, "NOT_VERIFIED")

    def test_digest_tampering_is_detected(self):
        proof, binding, execution = setup_case()
        registry = append_execution(ExecutionEvidenceRegistry(), proof, binding, execution)
        entry = registry.entries[0]
        tampered_execution = type(execution)(
            **{**execution.__dict__, "stdout": "tampered"}
        )
        tampered = ExecutionEvidenceRegistry((
            type(entry)(entry.evidence_id, entry.binding, tampered_execution),
        ))
        with self.assertRaises(ValueError):
            validate_execution_registry(tampered)

    def test_serialization_retains_order_and_digest(self):
        proof, binding, execution = setup_case()
        registry = append_execution(ExecutionEvidenceRegistry(), proof, binding, execution)
        data = to_dict(registry)
        self.assertEqual(data["schema_version"], "1.0")
        self.assertEqual(data["entries"][0]["execution"]["result_sha256"],
                         execution.result_sha256)


if __name__ == "__main__":
    unittest.main()
