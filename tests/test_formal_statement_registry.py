import unittest
from dataclasses import replace

from imia.formal_statement_registry import (
    FormalStatementRegistry, LeanDeclarationBinding, assess_lean_conformance,
    get_statement, register_statement, sha256_bytes, sha256_text,
    validate_statement_registry,
)
from imia.proof_search_execution import ProofSearchExecution


SOURCE = b"theorem sample_claim : True := by trivial\n"
TEXT = "For every natural number n, n = n."
ASSUMPTIONS = ("n is a natural number",)


def registry():
    return register_statement(
        FormalStatementRegistry(), problem_id="riemann-hypothesis",
        statement_id="rh-main", source_reference="source:official-spec",
        source_bytes=b"official statement source", statement_text=TEXT,
        assumptions=ASSUMPTIONS, scope="Exact benchmark statement",
    )


def binding(statement, **overrides):
    values = dict(
        problem_id=statement.problem_id, statement_id=statement.statement_id,
        statement_version=statement.version, declaration_name="sample_claim",
        formal_statement_sha256=statement.statement_text_sha256,
        formal_source_sha256=sha256_bytes(SOURCE),
        declared_assumptions=ASSUMPTIONS, coverage="COMPLETE",
        source_bytes=SOURCE,
    )
    values.update(overrides)
    return LeanDeclarationBinding(**values)


class FormalStatementRegistryTests(unittest.TestCase):
    def test_registration_and_digest_validation(self):
        reg = registry()
        validate_statement_registry(reg)
        self.assertEqual(get_statement(reg, "riemann-hypothesis", "rh-main").version, 1)

    def test_versions_are_append_only_and_prior_version_superseded(self):
        reg = registry()
        updated = register_statement(
            reg, problem_id="riemann-hypothesis", statement_id="rh-main",
            source_reference="source:revision-2", source_bytes=b"source v2",
            statement_text=TEXT + " Revised.", assumptions=ASSUMPTIONS,
            scope="Revised exact statement",
        )
        self.assertEqual([x.version for x in updated.versions], [1, 2])
        self.assertEqual(updated.versions[0].status, "SUPERSEDED")
        self.assertEqual(get_statement(updated, "riemann-hypothesis", "rh-main", 1).version, 1)

    def test_new_statement_does_not_supersede_unrelated_statement(self):
        reg = registry()
        updated = register_statement(
            reg, problem_id="riemann-hypothesis", statement_id="rh-secondary",
            source_reference="source:secondary", source_bytes=b"secondary source",
            statement_text="A distinct registered statement.",
            assumptions=("assumption B",), scope="Separate statement",
        )
        self.assertEqual(updated.versions[0].status, "REGISTERED")
        self.assertEqual(updated.versions[1].status, "REGISTERED")

    def test_statement_digest_tampering_rejected(self):
        item = registry().versions[0]
        with self.assertRaisesRegex(ValueError, "digest mismatch"):
            replace(item, statement_text="tampered").validate()

    def test_record_digest_tampering_rejected(self):
        item = registry().versions[0]
        with self.assertRaisesRegex(ValueError, "record digest"):
            replace(item, scope="tampered").validate()

    def test_assumptions_must_be_unique(self):
        with self.assertRaisesRegex(ValueError, "unique"):
            register_statement(
                FormalStatementRegistry(), problem_id="riemann-hypothesis",
                statement_id="bad", source_reference="src", source_bytes=b"x",
                statement_text=TEXT, assumptions=("A", "A"), scope="scope",
            )

    def test_metadata_conformance_is_not_proof(self):
        item = registry().versions[0]
        result = assess_lean_conformance(item, binding(item))
        self.assertEqual(result.status, "METADATA_CONFORMANT")
        self.assertEqual(result.proof_validity, "NOT_VERIFIED")
        self.assertFalse(result.claim_state_mutated)

    def test_statement_identity_mismatch(self):
        item = registry().versions[0]
        result = assess_lean_conformance(item, binding(item, statement_version=2))
        self.assertEqual(result.status, "STATEMENT_MISMATCH")

    def test_statement_digest_mismatch(self):
        item = registry().versions[0]
        result = assess_lean_conformance(item, binding(item, formal_statement_sha256="0" * 64))
        self.assertEqual(result.status, "STATEMENT_MISMATCH")

    def test_missing_assumptions_block(self):
        item = registry().versions[0]
        result = assess_lean_conformance(item, binding(item, declared_assumptions=()))
        self.assertEqual(result.status, "ASSUMPTION_MISMATCH")

    def test_declaration_missing_from_source(self):
        item = registry().versions[0]
        result = assess_lean_conformance(item, binding(item, declaration_name="absent"))
        self.assertEqual(result.status, "DECLARATION_MISMATCH")

    def test_source_digest_mismatch(self):
        item = registry().versions[0]
        result = assess_lean_conformance(item, binding(item, formal_source_sha256="0" * 64))
        self.assertEqual(result.status, "SOURCE_MISMATCH")

    def test_partial_coverage_never_advances(self):
        item = registry().versions[0]
        result = assess_lean_conformance(item, binding(item, coverage="PARTIAL"))
        self.assertEqual(result.status, "BLOCKED")

    def test_matching_execution_record_is_bound(self):
        item = registry().versions[0]
        execution = ProofSearchExecution(
            candidate_id="candidate-1", problem_id=item.problem_id,
            statement_sha256=item.statement_text_sha256,
            source_sha256=sha256_bytes(SOURCE), runner_profile="lean",
            runner_id="runner-1", arguments=(), lean_version="Lean 4",
            timeout_seconds=30, status="EXECUTED", returncode=0,
            stdout="success", stderr="", result_sha256="1" * 64,
        )
        result = assess_lean_conformance(item, binding(item), execution)
        self.assertEqual(result.status, "KERNEL_EXECUTION_RECORDED")
        self.assertEqual(result.execution_result_sha256, "1" * 64)
        self.assertEqual(result.proof_validity, "NOT_VERIFIED")

    def test_execution_for_other_statement_rejected(self):
        item = registry().versions[0]
        execution = ProofSearchExecution(
            candidate_id="candidate-1", problem_id=item.problem_id,
            statement_sha256="0" * 64, source_sha256=sha256_bytes(SOURCE),
            runner_profile="lean", runner_id="runner-1", arguments=(),
            lean_version="Lean 4", timeout_seconds=30, status="EXECUTED",
            returncode=0, stdout="", stderr="", result_sha256="2" * 64,
        )
        result = assess_lean_conformance(item, binding(item), execution)
        self.assertEqual(result.status, "EXECUTION_MISMATCH")

    def test_nonzero_execution_not_accepted(self):
        item = registry().versions[0]
        execution = ProofSearchExecution(
            candidate_id="candidate-1", problem_id=item.problem_id,
            statement_sha256=item.statement_text_sha256,
            source_sha256=sha256_bytes(SOURCE), runner_profile="lean",
            runner_id="runner-1", arguments=(), lean_version="Lean 4",
            timeout_seconds=30, status="FAILED", returncode=1,
            stdout="", stderr="error", result_sha256="3" * 64,
        )
        result = assess_lean_conformance(item, binding(item), execution)
        self.assertEqual(result.status, "EXECUTION_MISMATCH")

    def test_poincare_adapter_status_is_not_mutated(self):
        reg = register_statement(
            FormalStatementRegistry(), problem_id="poincare-conjecture",
            statement_id="poincare-historical", source_reference="historical-source",
            source_bytes=b"source", statement_text="Every closed simply connected 3-manifold is homeomorphic to the 3-sphere.",
            assumptions=("closed", "simply connected", "3-manifold"),
            scope="Historical positive-control reconstruction",
        )
        self.assertEqual(reg.versions[0].problem_id, "poincare-conjecture")
        self.assertEqual(reg.versions[0].status, "REGISTERED")


if __name__ == "__main__":
    unittest.main()
