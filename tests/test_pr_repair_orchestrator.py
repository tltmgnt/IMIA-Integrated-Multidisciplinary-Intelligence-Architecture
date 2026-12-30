import unittest
from dataclasses import replace

from imia.pr_repair_orchestrator import (
    CheckEvidence, ExecutionReceipt, HashChain, HostAuthorization,
    IndependentReview, PatchFile, PatchProposal, RepairPolicyError,
    assess_acceptance, validate_execution, validate_proposal,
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


def valid_receipt():
    return ExecutionReceipt(
        "exec-1", "proposal-1", SHA, "e" * 40, "worker-A",
        "ephemeral-container-v1", True, False, NOW,
    )


def valid_checks():
    return [
        CheckEvidence("unit", "success", SHA, "run-1"),
        CheckEvidence("integration", "success", SHA, "run-2"),
    ]


def valid_review():
    return IndependentReview("reviewer-B", SHA, "proposal-1", "APPROVE", (), NOW)


class RepairOrchestratorTests(unittest.TestCase):
    def test_authorized_patch_scope_passes(self):
        validate_proposal(proposal(), auth(), now=NOW)

    def test_path_traversal_and_windows_absolute_paths_are_rejected(self):
        for path in ("../secrets/token", "C:/temp/payload.py", r"C:\\temp\\payload.py"):
            with self.subTest(path=path), self.assertRaises(RepairPolicyError):
                validate_proposal(
                    proposal(path), auth(allowed_paths=(path,)), now=NOW
                )

    def test_protected_paths_are_rejected_even_if_allowlisted(self):
        with self.assertRaises(RepairPolicyError):
            validate_proposal(
                proposal(".github/workflows/deploy.yml"),
                auth(allowed_paths=(".github/workflows/deploy.yml",)),
                now=NOW,
            )

    def test_expired_and_inverted_approvals_are_rejected(self):
        for changes in (
            {"expires_at": "2026-12-30T11:59:00Z"},
            {"issued_at": "2026-12-30T13:00:00Z", "expires_at": "2026-12-30T12:00:00Z"},
        ):
            with self.subTest(changes=changes), self.assertRaises(RepairPolicyError):
                validate_proposal(proposal(), auth(**changes), now=NOW)

    def test_wrong_base_sha_is_rejected(self):
        with self.assertRaises(RepairPolicyError):
            validate_proposal(proposal(), auth(base_sha="d" * 40), now=NOW)

    def test_patch_size_and_invalid_statistics_are_rejected(self):
        with self.assertRaises(RepairPolicyError):
            validate_proposal(proposal(), auth(max_additions=4), now=NOW)
        with self.assertRaises(RepairPolicyError):
            validate_proposal(
                replace(proposal(), files=(replace(proposal().files[0], additions=True),)),
                auth(), now=NOW,
            )

    def test_invalid_authorization_limits_and_duplicate_allowlist_fail_closed(self):
        for changes in (
            {"max_files": 0},
            {"max_additions": -1},
            {"allowed_paths": ("src/repair.py", "src/repair.py")},
            {"approval_id": ""},
        ):
            with self.subTest(changes=changes), self.assertRaises(RepairPolicyError):
                validate_proposal(proposal(), auth(**changes), now=NOW)

    def test_execution_receipt_requires_network_disabled_and_no_secrets(self):
        validate_execution(proposal(), valid_receipt())
        with self.assertRaises(RepairPolicyError):
            validate_execution(proposal(), replace(valid_receipt(), network_disabled=False))
        with self.assertRaises(RepairPolicyError):
            validate_execution(proposal(), replace(valid_receipt(), secrets_mounted=True))

    def test_execution_receipt_rejects_malformed_timestamp(self):
        with self.assertRaises(RepairPolicyError):
            validate_execution(proposal(), replace(valid_receipt(), completed_at="not-a-date"))

    def test_acceptance_requires_exact_head_all_checks_and_independent_review(self):
        self.assertEqual(
            "ACCEPT_SOFTWARE_REPAIR_ONLY",
            assess_acceptance(
                expected_head_sha=SHA, checks=valid_checks(),
                required_checks=("unit", "integration"), review=valid_review(),
                implementation_worker_id="worker-A",
            ),
        )

    def test_stale_or_missing_check_evidence_requires_revalidation(self):
        self.assertEqual(
            "REVALIDATE",
            assess_acceptance(
                expected_head_sha=SHA,
                checks=[CheckEvidence("unit", "success", "f" * 40, "run-1")],
                required_checks=("unit",), review=valid_review(),
                implementation_worker_id="worker-A",
            ),
        )
        self.assertEqual(
            "REVALIDATE",
            assess_acceptance(
                expected_head_sha=SHA, checks=valid_checks(),
                required_checks=("unit", "security"), review=valid_review(),
                implementation_worker_id="worker-A",
            ),
        )

    def test_empty_run_id_and_duplicate_required_checks_are_blocked(self):
        self.assertEqual(
            "BLOCK",
            assess_acceptance(
                expected_head_sha=SHA,
                checks=[CheckEvidence("unit", "success", SHA, "")],
                required_checks=("unit",), review=valid_review(),
                implementation_worker_id="worker-A",
            ),
        )
        self.assertEqual(
            "BLOCK",
            assess_acceptance(
                expected_head_sha=SHA, checks=valid_checks(),
                required_checks=("unit", "unit"), review=valid_review(),
                implementation_worker_id="worker-A",
            ),
        )

    def test_failed_check_rejects_and_self_review_is_blocked(self):
        self.assertEqual(
            "REJECT",
            assess_acceptance(
                expected_head_sha=SHA,
                checks=[replace(valid_checks()[0], conclusion="failure")],
                required_checks=("unit",), review=valid_review(),
                implementation_worker_id="worker-A",
            ),
        )
        self.assertEqual(
            "BLOCK",
            assess_acceptance(
                expected_head_sha=SHA, checks=valid_checks(),
                required_checks=("unit",), review=replace(valid_review(), reviewer_id="worker-A"),
                implementation_worker_id="worker-A",
            ),
        )

    def test_hash_chain_detects_tampering_and_defends_against_alias_mutation(self):
        payload = {"nested": {"id": "p1"}}
        chain = HashChain()
        chain.append("PROPOSAL_CREATED", payload, occurred_at=NOW)
        payload["nested"]["id"] = "tampered"
        exposed = chain.events
        exposed[0]["payload"]["nested"]["id"] = "also-tampered"
        self.assertTrue(chain.verify())
        self.assertEqual("p1", chain.events[0]["payload"]["nested"]["id"])

        corrupted = chain.events
        corrupted[0]["payload"]["nested"]["id"] = "tampered"
        with self.assertRaises(RepairPolicyError):
            HashChain(corrupted)


if __name__ == "__main__":
    unittest.main()
