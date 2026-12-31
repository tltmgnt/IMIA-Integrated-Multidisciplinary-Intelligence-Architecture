# ruff: noqa: I001
import hashlib
import json
import unittest

from imia.tect_pr_repair import (
    REQUIRED_ROLES,
    AgentReport,
    RepairTask,
    TECTRepairOrchestrator,
)


BASE = "1" * 40
HEAD = "2" * 40


class Agent:
    def __init__(self, role, status="PASS", source_sha=HEAD, evidence=True):
        self.role = role
        self.status = status
        self.source_sha = source_sha
        self.evidence = evidence

    def review(self, task):
        refs = (f"ci://{self.role}",) if self.evidence else ()
        return AgentReport(self.role, self.status, self.source_sha,
                           f"{self.role} review", refs)


def agents(**overrides):
    result = {role: Agent(role) for role in REQUIRED_ROLES}
    result.update(overrides)
    return result


def task():
    return RepairTask("owner/repo", 1187, BASE, HEAD, "audit the proposed repair")


class TECTRepairOrchestratorTests(unittest.TestCase):
    def test_all_independent_roles_produce_review_ready_dossier(self):
        dossier = TECTRepairOrchestrator(agents()).run(task())
        self.assertEqual(dossier.disposition, "READY_FOR_INDEPENDENT_REVIEW")
        self.assertEqual(tuple(report.role for report in dossier.reports), REQUIRED_ROLES)
        self.assertEqual(len(dossier.dossier_sha256), 64)
        self.assertEqual(dossier.head_sha, HEAD)

        serialized = dossier.to_dict()
        unsigned = {key: value for key, value in serialized.items()
                    if key != "dossier_sha256"}
        expected = hashlib.sha256(json.dumps(
            unsigned, sort_keys=True, separators=(",", ":"), ensure_ascii=False
        ).encode("utf-8")).hexdigest()
        self.assertEqual(dossier.dossier_sha256, expected)

    def test_missing_role_blocks_readiness(self):
        configured = agents()
        configured.pop("test_design")
        dossier = TECTRepairOrchestrator(configured).run(task())
        self.assertEqual(dossier.disposition, "BLOCKED")
        self.assertIn("test_design", dossier.missing_roles)

    def test_fail_report_rejects_dossier(self):
        dossier = TECTRepairOrchestrator(
            agents(adversarial_auditor=Agent("adversarial_auditor", "FAIL"))
        ).run(task())
        self.assertEqual(dossier.disposition, "REJECT")

    def test_stale_source_sha_blocks_dossier(self):
        dossier = TECTRepairOrchestrator(
            agents(root_cause=Agent("root_cause", source_sha=BASE))
        ).run(task())
        self.assertEqual(dossier.disposition, "BLOCKED")
        self.assertIn("root_cause", dossier.missing_roles)

    def test_pass_without_evidence_blocks_dossier(self):
        dossier = TECTRepairOrchestrator(
            agents(evidence_controller=Agent("evidence_controller", evidence=False))
        ).run(task())
        self.assertEqual(dossier.disposition, "BLOCKED")

    def test_agent_exception_is_recorded_and_blocks(self):
        class Broken:
            def review(self, _task):
                raise RuntimeError("private provider detail")

        dossier = TECTRepairOrchestrator(
            agents(ci_triage=Broken())
        ).run(task())
        self.assertEqual(dossier.disposition, "BLOCKED")
        self.assertEqual(dossier.errors, ("ci_triage: RuntimeError",))
        self.assertNotIn("private provider detail", dossier.to_json())

    def test_invalid_task_is_rejected(self):
        with self.assertRaises(ValueError):
            TECTRepairOrchestrator(agents()).run(
                RepairTask("owner/repo", True, BASE, HEAD, "objective")
            )

    def test_report_role_mismatch_blocks_dossier(self):
        configured = agents()
        configured["root_cause"] = Agent("patch_review")
        dossier = TECTRepairOrchestrator(configured).run(task())
        self.assertEqual(dossier.disposition, "BLOCKED")
        self.assertIn("root_cause", dossier.missing_roles)


if __name__ == "__main__":
    unittest.main()
