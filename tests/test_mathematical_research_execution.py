import unittest
from imia.execution_evidence_registry import ExecutionEvidenceRegistry
from imia.formal_statement_registry import FormalStatementRegistry, register_statement
from imia.proof_registry import Claim, Dependency, ProofRegistry
from imia.proof_search_execution import ProofSearchRequest, RunnerResult
from imia.mathematical_research_execution import (
    ResearchExecutionTask, execute_mathematical_research_plan,
    order_research_tasks, validate_mathematical_research_execution_report,
)


class MathematicalResearchExecutionTests(unittest.TestCase):
    def setUp(self):
        self.problem = "riemann-hypothesis"
        self.statement = "Synthetic theorem statement for orchestration tests."
        self.source = b"synthetic formal source"
        self.source_digest = __import__("hashlib").sha256(self.source).hexdigest()
        self.statements = register_statement(
            FormalStatementRegistry(), problem_id=self.problem,
            statement_id="rh-test-statement", source_reference="synthetic:test",
            source_bytes=self.source, statement_text=self.statement,
            assumptions=("synthetic assumption",), scope="Tests only",
        )
        self.proofs = ProofRegistry(claims=[
            Claim(id=self.problem + ":claim-1", statement=self.statement,
                  provenance=(self.problem,))
        ])

    def task(self, task_id, dependencies=(), candidate=None):
        return ResearchExecutionTask(
            task_id=task_id, claim_id=self.problem + ":claim-1",
            statement_id="rh-test-statement", statement_version=1,
            request=ProofSearchRequest(
                candidate_id=candidate or "candidate:" + task_id,
                problem_id=self.problem, statement=self.statement,
                source_sha256=self.source_digest, runner_profile="test-lean",
                lean_version="4.12.0", timeout_seconds=10, max_output_bytes=1024,
            ), depends_on=tuple(dependencies),
        )

    @staticmethod
    def runner(request):
        return RunnerResult(runner_id="test-runner", returncode=0, stdout="checked")

    def test_topological_order_is_deterministic(self):
        ordered = order_research_tasks((self.task("c", ("b",)), self.task("b", ("a",)), self.task("a")))
        self.assertEqual([x.task_id for x in ordered], ["a", "b", "c"])

    def test_cycle_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "cycle"):
            order_research_tasks((self.task("a", ("b",)), self.task("b", ("a",))))

    def test_unknown_dependency_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "unknown task"):
            order_research_tasks((self.task("a", ("missing",)),))

    def test_runner_success_unlocks_dependent_tasks(self):
        report = execute_mathematical_research_plan(
            (self.task("b", ("a",)), self.task("a",)),
            statement_registry=self.statements, proof_registry=self.proofs,
            runner=self.runner,
        )
        self.assertEqual([x.status for x in report.task_results], ["EXECUTED", "EXECUTED"])
        self.assertEqual(len(report.execution_registry.entries), 2)
        validate_mathematical_research_execution_report(report)

    def test_missing_runner_records_not_run_and_blocks_dependent(self):
        report = execute_mathematical_research_plan(
            (self.task("b", ("a",)), self.task("a",)),
            statement_registry=self.statements, proof_registry=self.proofs,
        )
        by_id = {x.task_id: x for x in report.task_results}
        self.assertEqual(by_id["a"].status, "NOT_RUN")
        self.assertEqual(by_id["b"].status, "BLOCKED")
        self.assertEqual(len(report.execution_registry.entries), 1)

    def test_timeout_blocks_dependent(self):
        def timeout(_):
            return RunnerResult(runner_id="test-runner", returncode=None, timed_out=True)
        report = execute_mathematical_research_plan(
            (self.task("a"), self.task("b", ("a",))),
            statement_registry=self.statements, proof_registry=self.proofs, runner=timeout,
        )
        self.assertEqual([x.status for x in report.task_results], ["TIMED_OUT", "BLOCKED"])

    def test_exact_statement_binding_is_required(self):
        wrong = self.task("a")
        request = wrong.request
        from dataclasses import replace
        wrong = replace(wrong, request=replace(request, statement="different statement"))
        with self.assertRaisesRegex(ValueError, "exactly match"):
            execute_mathematical_research_plan(
                (wrong,), statement_registry=self.statements,
                proof_registry=self.proofs, runner=self.runner,
            )

    def test_source_digest_binding_is_required(self):
        wrong = self.task("a")
        from dataclasses import replace
        wrong = replace(wrong, request=replace(wrong.request, source_sha256="0" * 64))
        with self.assertRaisesRegex(ValueError, "source digest"):
            execute_mathematical_research_plan(
                (wrong,), statement_registry=self.statements,
                proof_registry=self.proofs, runner=self.runner,
            )

    def test_claim_registry_is_not_promoted(self):
        before = self.proofs.to_dict()
        report = execute_mathematical_research_plan(
            (self.task("a"),), statement_registry=self.statements,
            proof_registry=self.proofs, runner=self.runner,
        )
        self.assertEqual(self.proofs.to_dict(), before)
        self.assertEqual(report.proof_validity, "NOT_VERIFIED")
        self.assertFalse(report.claim_state_mutated)

    def test_runner_failure_is_preserved(self):
        def fail(_):
            return RunnerResult(runner_id="test-runner", returncode=1, stderr="failed")
        report = execute_mathematical_research_plan(
            (self.task("a"),), statement_registry=self.statements,
            proof_registry=self.proofs, runner=fail,
        )
        self.assertEqual(report.task_results[0].status, "FAILED")
        self.assertEqual(len(report.execution_registry.entries), 1)

    def test_duplicate_candidate_execution_identity_is_rejected(self):
        tasks = (self.task("a", candidate="same"), self.task("b", candidate="same"))
        report = execute_mathematical_research_plan(
            tasks, statement_registry=self.statements,
            proof_registry=self.proofs, runner=self.runner,
        )
        # Identical request/result digests cannot be appended twice for one candidate.
        self.assertEqual(len(report.execution_registry.entries), 1)
        self.assertEqual(report.task_results[0].status, "EXECUTED")
        self.assertEqual(report.task_results[1].status, "FAILED")

    def test_report_digest_tampering_is_rejected(self):
        from dataclasses import replace
        report = execute_mathematical_research_plan(
            (self.task("a"),), statement_registry=self.statements,
            proof_registry=self.proofs, runner=self.runner,
        )
        with self.assertRaisesRegex(ValueError, "digest"):
            validate_mathematical_research_execution_report(
                replace(report, report_sha256="0" * 64)
            )


if __name__ == "__main__":
    unittest.main()
