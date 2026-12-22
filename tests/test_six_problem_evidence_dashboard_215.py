"""Synthetic tests for Milestone 215 portfolio dashboard."""
import unittest
from dataclasses import replace

from imia.six_problem_evidence_dashboard_215 import (
    MILLENNIUM_PROBLEMS, REQUIRED_EVIDENCE, DossierSnapshot,
    build_portfolio_dashboard, validate_dashboard,
)


def dossier(problem_id, *, complete=True, reproduction="REPRODUCED",
            adjudication="CONSENSUS_UPHELD"):
    evidence = tuple((name, f"sha256:{name}") for name in REQUIRED_EVIDENCE) if complete else (
        ("problem_statement", "ref:statement"),)
    return DossierSnapshot(problem_id, evidence, (), reproduction, adjudication,
                           2, 2, "rev-1")


class DashboardTests(unittest.TestCase):
    def test_empty_portfolio_reports_all_six_missing(self):
        result = build_portfolio_dashboard([])
        self.assertEqual(result.missing_dossiers, MILLENNIUM_PROBLEMS)
        self.assertEqual(result.evidence_items_expected, 42)
        self.assertEqual(result.evidence_items_supplied, 0)
        self.assertEqual(result.portfolio_evidence_coverage, 0.0)
        self.assertEqual(result.review_ready_count, 0)

    def test_complete_dossier_is_review_ready_not_proof_verified(self):
        result = build_portfolio_dashboard([dossier(MILLENNIUM_PROBLEMS[0])])
        self.assertEqual(result.review_ready_count, 1)
        self.assertEqual(result.dossier_statuses[0].evidence_coverage, 1.0)
        self.assertEqual(result.proof_validity, "NOT_VERIFIED")
        self.assertEqual(result.theorem_resolution, "NOT_ASSESSED")
        self.assertFalse(result.claim_state_mutated)

    def test_partial_evidence_lists_every_missing_item(self):
        result = build_portfolio_dashboard([dossier(MILLENNIUM_PROBLEMS[0], complete=False)])
        status = result.dossier_statuses[0]
        self.assertEqual(status.missing_evidence, REQUIRED_EVIDENCE[1:])
        self.assertFalse(status.review_ready)

    def test_unreproduced_dossier_is_blocked(self):
        result = build_portfolio_dashboard([
            dossier(MILLENNIUM_PROBLEMS[0], reproduction="IN_PROGRESS")])
        self.assertIn("REPRODUCTION:IN_PROGRESS", result.dossier_statuses[0].blockers)

    def test_disputed_adjudication_is_blocked(self):
        result = build_portfolio_dashboard([
            dossier(MILLENNIUM_PROBLEMS[0], adjudication="DISPUTED")])
        self.assertIn("ADJUDICATION:DISPUTED", result.dossier_statuses[0].blockers)

    def test_duplicate_dossier_rejected(self):
        with self.assertRaises(ValueError):
            build_portfolio_dashboard([dossier(MILLENNIUM_PROBLEMS[0]),
                                       dossier(MILLENNIUM_PROBLEMS[0])])

    def test_invalid_consensus_without_independent_reviewers_rejected(self):
        bad = replace(dossier(MILLENNIUM_PROBLEMS[0]), accepted_reviewer_count=1,
                      independent_organization_count=1)
        with self.assertRaises(ValueError):
            build_portfolio_dashboard([bad])

    def test_tampering_detected(self):
        result = build_portfolio_dashboard([dossier(MILLENNIUM_PROBLEMS[0])])
        self.assertTrue(validate_dashboard(result))
        with self.assertRaises(ValueError):
            validate_dashboard(replace(result, review_ready_count=6))

    def test_custom_scope_must_be_unique_and_supported(self):
        with self.assertRaises(ValueError):
            build_portfolio_dashboard([], expected_problem_ids=("p_vs_np", "p_vs_np"))


if __name__ == "__main__":
    unittest.main()
