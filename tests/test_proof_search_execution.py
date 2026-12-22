import unittest

from imia.proof_search_execution import (
    ProofSearchRequest, RunnerResult, execute_proof_search,
)


def request(**overrides):
    values = dict(
        candidate_id="candidate-17",
        problem_id="riemann-hypothesis",
        statement="forall n : Nat, n = n",
        source_sha256="a" * 64,
        runner_profile="lean4-mathlib",
        arguments=("lake", "env", "lean", "Candidate.lean"),
        lean_version="v4.12.0",
        timeout_seconds=30,
        max_output_bytes=1000,
    )
    values.update(overrides)
    return ProofSearchRequest(**values)


class ProofSearchExecutionTests(unittest.TestCase):
    def test_without_runner_is_not_run(self):
        result = execute_proof_search(request())
        self.assertEqual(result.status, "NOT_RUN")
        self.assertEqual(result.proof_validity, "NOT_VERIFIED")
        self.assertIsNone(result.runner_id)

    def test_success_is_execution_not_proof_acceptance(self):
        seen = []
        def fake_runner(req):
            seen.append(req.candidate_id)
            return RunnerResult("test-double", 0, "Build completed", "")
        result = execute_proof_search(request(), fake_runner)
        self.assertEqual(seen, ["candidate-17"])
        self.assertEqual(result.status, "EXECUTED")
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.proof_validity, "NOT_VERIFIED")
        self.assertEqual(len(result.statement_sha256), 64)
        self.assertEqual(len(result.result_sha256), 64)

    def test_nonzero_exit_is_failed(self):
        result = execute_proof_search(
            request(), lambda _: RunnerResult("fake", 1, "", "type mismatch")
        )
        self.assertEqual(result.status, "FAILED")
        self.assertEqual(result.stderr, "type mismatch")

    def test_timeout_is_distinct(self):
        result = execute_proof_search(
            request(), lambda _: RunnerResult("fake", None, "", "", True)
        )
        self.assertEqual(result.status, "TIMED_OUT")

    def test_output_limit_is_enforced(self):
        result = execute_proof_search(
            request(max_output_bytes=2),
            lambda _: RunnerResult("fake", 0, "large", ""),
        )
        self.assertEqual(result.status, "FAILED")
        self.assertEqual(result.stderr, "OUTPUT_LIMIT_EXCEEDED")

    def test_runner_exception_does_not_leak_exception_text(self):
        def broken(_):
            raise RuntimeError("secret token")
        result = execute_proof_search(request(), broken)
        self.assertEqual(result.status, "FAILED")
        self.assertNotIn("secret token", result.stderr)
        self.assertEqual(result.stderr, "RUNNER_ERROR:RuntimeError")

    def test_candidate_identity_and_statement_digest_are_bound(self):
        first = execute_proof_search(
            request(), lambda _: RunnerResult("fake", 0)
        )
        second = execute_proof_search(
            request(candidate_id="candidate-18", statement="forall n : Nat, n + 0 = n"),
            lambda _: RunnerResult("fake", 0),
        )
        self.assertNotEqual(first.candidate_id, second.candidate_id)
        self.assertNotEqual(first.statement_sha256, second.statement_sha256)
        self.assertNotEqual(first.result_sha256, second.result_sha256)

    def test_invalid_request_is_rejected_before_runner(self):
        called = []
        with self.assertRaises(ValueError):
            execute_proof_search(request(source_sha256="bad"),
                                 lambda req: called.append(req))
        self.assertEqual(called, [])

    def test_invalid_timeout_and_arguments_are_rejected(self):
        with self.assertRaises(ValueError):
            execute_proof_search(request(timeout_seconds=0))
        with self.assertRaises(ValueError):
            execute_proof_search(request(arguments=["lean"]))


if __name__ == "__main__":
    unittest.main()
