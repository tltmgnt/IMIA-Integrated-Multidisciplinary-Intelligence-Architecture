"""Regression tests for the read-only PR repair evidence collector."""
import importlib.util
from pathlib import Path
import unittest

MODULE_PATH = Path(__file__).resolve().parents[1] / "scripts" / "collect_pr_repair_evidence.py"
SPEC = importlib.util.spec_from_file_location("collect_pr_repair_evidence", MODULE_PATH)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(MODULE)


class RepairEvidenceTests(unittest.TestCase):
    def test_failed_workflow_with_no_jobs_is_not_a_diagnosed_job_failure(self):
        self.assertEqual(
            MODULE.classify_run({"status": "completed", "conclusion": "failure"}, [], None),
            "FAILED_WORKFLOW_NO_JOBS_REPORTED",
        )

    def test_failed_workflow_with_job_api_error_is_inconclusive(self):
        self.assertEqual(
            MODULE.classify_run(
                {"status": "completed", "conclusion": "failure"}, [], "HTTP 503"
            ),
            "FAILED_WORKFLOW_JOB_EVIDENCE_UNAVAILABLE",
        )

    def test_failed_job_is_reported_without_inventing_step_root_cause(self):
        self.assertEqual(
            MODULE.classify_run(
                {"status": "completed", "conclusion": "failure"},
                [{"conclusion": "failure"}],
                None,
            ),
            "FAILED_JOB_REPORTED",
        )

    def test_success_is_scope_limited(self):
        self.assertEqual(
            MODULE.classify_run({"status": "completed", "conclusion": "success"}, [], None),
            "WORKFLOW_SUCCEEDED_SCOPE_LIMITED",
        )

    def test_stale_workflow_run_is_not_used_for_target_head(self):
        self.assertEqual(
            MODULE.classify_run(
                {"status": "completed", "conclusion": "success", "head_sha": "b" * 40},
                [],
                None,
                expected_sha="a" * 40,
            ),
            "STALE_RUN_NOT_FOR_TARGET_HEAD",
        )

    def test_pending_workflow_is_not_a_pass(self):
        self.assertEqual(
            MODULE.classify_run({"status": "in_progress", "conclusion": None}, [], None),
            "PENDING",
        )

    def test_redacts_authorization_values(self):
        value = "token=abc123 Authorization: Bearer secret-value"
        redacted = MODULE.redact(value)
        self.assertNotIn("abc123", redacted)
        self.assertNotIn("secret-value", redacted)

    def test_rejects_invalid_repository_and_pr_number(self):
        class NoCalls:
            def get(self, path):
                raise AssertionError("API must not be called for invalid input")
        for invalid_repo in ("../bad", "owner/../repo", "owner/repo/extra", "/repo", "owner/"):
            with self.subTest(repository=invalid_repo), self.assertRaises(ValueError):
                MODULE.collect(invalid_repo, 1183, NoCalls())
        with self.assertRaises(ValueError):
            MODULE.collect("owner/repo", 0, NoCalls())


    def test_reader_rejects_absolute_url_before_forwarding_token(self):
        from unittest.mock import patch

        reader = MODULE.GitHubReader("sensitive-token")
        with patch.object(MODULE.urllib.request, "urlopen") as urlopen:
            with self.assertRaisesRegex(ValueError, "absolute-path reference"):
                reader.get("https://attacker.example/collect")
            urlopen.assert_not_called()

if __name__ == "__main__":
    unittest.main()
