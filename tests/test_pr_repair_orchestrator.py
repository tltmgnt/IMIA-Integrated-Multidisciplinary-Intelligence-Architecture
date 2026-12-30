import unittest
from dataclasses import replace

from imia.pr_repair_orchestrator import (
    CheckEvidence,
    ExecutionReceipt,
    HashChain,
    HostAuthorization,
    IndependentReview,
    PatchFile,
    PatchProposal,
    RepairPolicyError,
    assess_acceptance,
    validate_execution,
    validate_proposal,
)

SHA = "a" * 40
DIGEST = "b" * 64
NOW = "2026-12-30T12:00:00Z"


def auth(**changes):
    base = HostAuthorization(
        actor="human-approver", repository="org/repo", pr_number=9, base_sha=SHA,
        allowed_paths=("src/repair.py",), max_files=1, max_additions=100,
        max_deletions=100, issued_at="2026-12-30T11:00:00Z",
        expires_at="2026-12-30T13:00:00Z", approval_id="approval-1",
    )
    return replace(base, **changes)


def proposal(path="src/repair.py"):
    return PatchProposal("org/repo", 9, SHA, "worker-A",
                         (PatchFile(path, DIGEST, "c" * 64, 5, 1),), "proposal-1")


class RepairOrchestratorTests(unittest.TestCase):
    def test_authorized_patch_scope_passes(self):
        validate_proposal(proposal(), auth(), now=NOW)

    def test_path_traversal_is_rejected(self):
        with self.assertRaises(RepairPolicyError):
            validate_proposal(proposal("../secrets/token"), auth(allowed_paths=("../secrets/token",)), now=NOW)

    def test_protected_paths_are_rejected_even_if_allowlisted(self):
        with self.assertRaises(RepairPolicyError):
            validate_proposal(proposal(".github/workflows/deploy.yml"),
                              auth(allowed_paths=(".github/workflows/deploy.yml",)), now=NOW)

    def test_expired_approval_is_rejected(self):
        with self.assertRaises(RepairPolicyError):
            validate_proposal(proposal(), auth(expires_at="2026-12-30T11:59:00Z"), now=NOW)

    def test_wrong_base_sha_is_rejected(self):
        with self.assertRaises(RepairPolicyError):
            validate_proposal(proposal(), auth(base_sha="d" * 40), now=NOW)

    def test_patch_size_limit_is_enforced(self):
        with self.assertRaises(RepairPolicyError):
            validate_proposal(proposal(), auth(max_additions=4), now=NOW)

    def test_execution_receipt_requires_network_disabled_and_no_secrets(self):
        receipt = ExecutionReceipt("exec-1", "proposal-1", SHA, "e" * 40,
                                   "worker-A", "ephemeral-container-v1", True, False, NOW)
        validate_execution(proposal(), receipt)
        with self.assertRaises(RepairPolicyError):
            validate_execution(proposal(), replace(receipt, network_disabled=False))

    def test_acceptance_requires_exact_head_all_checks_and_independent_review(self):
        checks = [CheckEvidence("unit", "success", SHA, "run-1"),
                  CheckEvidence("integration", "success", SHA, "run-2")]
        review = IndependentReview("reviewer-B", SHA, "proposal-1", "APPROVE", (), NOW)
        self.assertEqual("ACCEPT_SOFTWARE_REPAIR_ONLY",
                         assess_acceptance(expected_head_sha=SHA, checks=checks,
                                           required_checks=("unit", "integration"),
                                           review=review, implementation_worker_id="worker-A"))

    def test_stale_check_evidence_requires_revalidation(self):
        checks = [CheckEvidence("unit", "success", "f" * 40, "run-1")]
        review = IndependentReview("reviewer-B", SHA, "proposal-1", "APPROVE", (), NOW)
        self.assertEqual("REVALIDATE",
                         assess_acceptance(expected_head_sha=SHA, checks=checks,
                                           required_checks=("unit",), review=review,
                                           implementation_worker_id="worker-A"))

    def test_self_review_is_blocked(self):
        review = IndependentReview("worker-A", SHA, "proposal-1", "APPROVE", (), NOW)
        self.assertEqual("BLOCK",
                         assess_acceptance(expected_head_sha=SHA,
                                           checks=[CheckEvidence("unit", "success", SHA, "run-1")],
                                           required_checks=("unit",), review=review,
                                           implementation_worker_id="worker-A"))

    def test_hash_chain_detects_tampering(self):
        chain = HashChain()
        chain.append("PROPOSAL_CREATED", {"id": "p1"}, occurred_at=NOW)
        chain.append("TESTS_PASSED", {"head": SHA}, occurred_at=NOW)
        self.assertTrue(HashChain(chain.events).verify())
        corrupted = [dict(item) for item in chain.events]
        corrupted[0]["payload"] = {"id": "tampered"}
        with self.assertRaises(RepairPolicyError):
            HashChain(corrupted)


if __name__ == "__main__":
    unittest.main()
