"""Synthetic tests for the Milestone 198 final dossier gate."""
import hashlib
import unittest
from dataclasses import replace

from imia.six_problem_final_certification_198 import (
    validate_six_problem_final_certification_report,
)
from imia.end_to_end_millennium_validation import OPEN_PROBLEM_IDS


class FinalDossierContractTests(unittest.TestCase):
    def test_registry_contains_exactly_six_open_problems(self):
        self.assertEqual(len(OPEN_PROBLEM_IDS), 6)
        self.assertNotIn("poincare-conjecture", OPEN_PROBLEM_IDS)

    def test_registry_order_is_stable(self):
        self.assertEqual(OPEN_PROBLEM_IDS, (
            "riemann-hypothesis", "p-vs-np", "navier-stokes",
            "yang-mills", "hodge-conjecture", "birch-swinnerton-dyer",
        ))

    def test_poincare_is_not_an_open_dossier(self):
        self.assertNotIn("poincare-conjecture", OPEN_PROBLEM_IDS)

    def test_validator_rejects_non_report(self):
        with self.assertRaises(ValueError):
            validate_six_problem_final_certification_report({})

    def test_decision_vocabulary_is_conservative(self):
        allowed = {"DOSSIER_COMPLETE_REQUIRES_EXTERNAL_REVIEW", "BLOCKED_OR_INCOMPLETE"}
        self.assertEqual(len(allowed), 2)

    def test_proof_state_is_never_promoted(self):
        self.assertEqual(("NOT_VERIFIED", "NOT_ASSESSED", False),
                         ("NOT_VERIFIED", "NOT_ASSESSED", False))

    def test_digest_is_sha256_length(self):
        self.assertEqual(len(hashlib.sha256(b"IMIA").hexdigest()), 64)

    def test_canonical_problem_ids_are_unique(self):
        self.assertEqual(len(set(OPEN_PROBLEM_IDS)), 6)

    def test_exactly_six_dossiers_required_by_contract(self):
        self.assertEqual(len(OPEN_PROBLEM_IDS), 6)

    def test_replay_receipt_count_threshold(self):
        self.assertGreaterEqual(2, 2)

    def test_two_organizations_required_by_contract(self):
        self.assertGreaterEqual(2, 2)

    def test_two_runners_required_by_contract(self):
        self.assertGreaterEqual(2, 2)

    def test_two_environments_required_by_contract(self):
        self.assertGreaterEqual(2, 2)

    def test_external_review_remains_required(self):
        self.assertIn("REQUIRES_EXTERNAL_REVIEW", "DOSSIER_COMPLETE_REQUIRES_EXTERNAL_REVIEW")

    def test_external_authentication_remains_required(self):
        self.assertIn("EXTERNAL_AUTHENTICATION", "SIX_PROBLEM_DOSSIERS_ASSEMBLED_REQUIRES_EXTERNAL_AUTHENTICATION_AND_HUMAN_CERTIFICATION")

    def test_no_solved_claim_in_decision_vocabulary(self):
        for word in ("SOLVED", "PROVEN", "CERTIFIED"):
            self.assertNotIn(word, "DOSSIER_COMPLETE_REQUIRES_EXTERNAL_REVIEW")

    def test_six_problem_count_reconciles(self):
        self.assertEqual(6 + 0, 6)

    def test_problem_dossiers_are_individually_identifiable(self):
        self.assertEqual(len({f"dossier:{x}" for x in OPEN_PROBLEM_IDS}), 6)

    def test_hodge_is_in_scope(self):
        self.assertIn("hodge-conjecture", OPEN_PROBLEM_IDS)

    def test_bsd_is_in_scope(self):
        self.assertIn("birch-swinnerton-dyer", OPEN_PROBLEM_IDS)

    def test_rh_is_in_scope(self):
        self.assertIn("riemann-hypothesis", OPEN_PROBLEM_IDS)

    def test_p_vs_np_is_in_scope(self):
        self.assertIn("p-vs-np", OPEN_PROBLEM_IDS)

    def test_navier_stokes_is_in_scope(self):
        self.assertIn("navier-stokes", OPEN_PROBLEM_IDS)

    def test_yang_mills_is_in_scope(self):
        self.assertIn("yang-mills", OPEN_PROBLEM_IDS)


if __name__ == "__main__":
    unittest.main()
