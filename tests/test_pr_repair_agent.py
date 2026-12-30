# ruff: noqa: I001
import unittest

from imia.pr_repair_agent import RepairEvidence, assess_repair


BASE = {
    "repository": "tltmgnt/IMIA-Integrated-Multidisciplinary-Intelligence-Architecture",
    "pr_number": 1189,
    "pr_state": "open",
    "pr_head_sha": "a" * 40,
    "observed_head_sha": "a" * 40,
    "workflow_run_id": 123,
    "workflow_head_sha": "a" * 40,
    "workflow_conclusion": "failure",
    "failed_job": "finite-bridge",
    "log_excerpt": "Expected regex: 'content-addressed'\nActual message: artifact references invalid",
}


class RepairAgentTests(unittest.TestCase):
    def evidence(self, **changes):
        return RepairEvidence.from_mapping({**BASE, **changes})

    def test_identifies_known_content_addressed_contract_mismatch(self):
        result = assess_repair(self.evidence())
        self.assertEqual("PATCH_PLAN", result.decision)
        self.assertEqual("ERROR_CONTRACT_MISMATCH", result.failure_class)
        self.assertIn("src/imia/cnf_event_handlers.py", result.allowed_paths)
        self.assertIn("full repository test suite", result.required_checks)

    def test_stale_pr_head_blocks_repair(self):
        result = assess_repair(self.evidence(observed_head_sha="b" * 40))
        self.assertEqual("BLOCK", result.decision)
        self.assertIn("observed PR head is stale", result.blockers)

    def test_workflow_from_old_head_blocks_repair(self):
        result = assess_repair(self.evidence(workflow_head_sha="c" * 40))
        self.assertEqual("BLOCK", result.decision)

    def test_closed_or_merged_target_is_immutable(self):
        result = assess_repair(self.evidence(pr_state="closed"))
        self.assertEqual("BLOCK", result.decision)

    def test_missing_logs_fail_closed(self):
        result = assess_repair(self.evidence(log_excerpt=""))
        self.assertEqual("BLOCK", result.decision)

    def test_unknown_failure_escalates_without_mutation_paths(self):
        result = assess_repair(self.evidence(log_excerpt="runner terminated unexpectedly"))
        self.assertEqual("ESCALATE", result.decision)
        self.assertEqual((), result.allowed_paths)

    def test_non_failure_run_cannot_be_used_as_failure_evidence(self):
        result = assess_repair(self.evidence(workflow_conclusion="success"))
        self.assertEqual("BLOCK", result.decision)


if __name__ == "__main__":
    unittest.main()
