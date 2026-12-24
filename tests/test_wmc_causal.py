"""Tests for the WMC-03 causal-identification evaluator."""
import unittest

from imia.wmc_causal import CausalEvaluationError, evaluate_wmc03_trial


class WMCCausalEvaluationTests(unittest.TestCase):
    def test_randomized_trial_recovers_known_finite_sample_ate(self):
        records = [
            {
                "unit_id": "u1", "treatment": 0, "outcome": 1.0,
                "assignment_probability": 0.5,
                "potential_outcome_0": 1.0, "potential_outcome_1": 3.0,
                "predicted_potential_outcome_0": 1.2,
                "predicted_potential_outcome_1": 2.8,
            },
            {
                "unit_id": "u2", "treatment": 1, "outcome": 4.0,
                "assignment_probability": 0.5,
                "potential_outcome_0": 2.0, "potential_outcome_1": 4.0,
                "predicted_potential_outcome_0": 2.0,
                "predicted_potential_outcome_1": 4.5,
            },
            {
                "unit_id": "u3", "treatment": 0, "outcome": 2.0,
                "assignment_probability": 0.5,
                "potential_outcome_0": 2.0, "potential_outcome_1": 4.0,
                "predicted_potential_outcome_0": 2.0,
                "predicted_potential_outcome_1": 4.0,
            },
            {
                "unit_id": "u4", "treatment": 1, "outcome": 5.0,
                "assignment_probability": 0.5,
                "potential_outcome_0": 3.0, "potential_outcome_1": 5.0,
                "predicted_potential_outcome_0": 3.0,
                "predicted_potential_outcome_1": 5.0,
            },
        ]
        result = evaluate_wmc03_trial(records, assignment_design="randomized")
        self.assertEqual(result["primary_ate_estimator"], "HORVITZ_THOMPSON")
        self.assertAlmostEqual(result["ate_estimate"], 2.0)
        self.assertAlmostEqual(result["simulation_oracle"]["finite_sample_ate"], 2.0)
        self.assertAlmostEqual(
            result["counterfactual_prediction"]["individual_treatment_effect_mae"], 0.175
        )
        self.assertFalse(result["scientific_claim"])
        self.assertEqual(result["researchos_submission_status"], "NOT_SUBMITTED")

    def test_observational_adjustment_controls_stratum_composition(self):
        records = [
            {"unit_id": "a0", "treatment": 0, "outcome": 0.0, "confounder_stratum": "low"},
            {"unit_id": "a1", "treatment": 1, "outcome": 2.0, "confounder_stratum": "low"},
            {"unit_id": "b0", "treatment": 0, "outcome": 10.0, "confounder_stratum": "high"},
            {"unit_id": "b1", "treatment": 1, "outcome": 12.0, "confounder_stratum": "high"},
        ]
        result = evaluate_wmc03_trial(records, assignment_design="observational")
        self.assertEqual(result["primary_ate_estimator"], "STRATIFIED_STANDARDIZATION")
        self.assertAlmostEqual(result["ate_estimate"], 2.0)
        self.assertEqual(len(result["stratified_adjustment"]["strata"]), 2)

    def test_observational_overlap_failure_fails_closed(self):
        records = [
            {"unit_id": "a0", "treatment": 0, "outcome": 0.0, "confounder_stratum": "low"},
            {"unit_id": "a1", "treatment": 1, "outcome": 2.0, "confounder_stratum": "low"},
            {"unit_id": "b0", "treatment": 0, "outcome": 10.0, "confounder_stratum": "high"},
        ]
        with self.assertRaisesRegex(CausalEvaluationError, "overlap failed"):
            evaluate_wmc03_trial(records, assignment_design="observational")

    def test_duplicate_units_and_inconsistent_oracle_are_rejected(self):
        duplicate = [
            {"unit_id": "same", "treatment": 0, "outcome": 1.0,
             "assignment_probability": 0.5},
            {"unit_id": "same", "treatment": 1, "outcome": 2.0,
             "assignment_probability": 0.5},
        ]
        with self.assertRaisesRegex(CausalEvaluationError, "duplicate"):
            evaluate_wmc03_trial(duplicate, assignment_design="randomized")

        inconsistent = [
            {"unit_id": "x", "treatment": 0, "outcome": 9.0,
             "assignment_probability": 0.5,
             "potential_outcome_0": 1.0, "potential_outcome_1": 2.0},
            {"unit_id": "y", "treatment": 1, "outcome": 2.0,
             "assignment_probability": 0.5,
             "potential_outcome_0": 1.0, "potential_outcome_1": 2.0},
        ]
        with self.assertRaisesRegex(CausalEvaluationError, "consistency"):
            evaluate_wmc03_trial(inconsistent, assignment_design="randomized")

    def test_counterfactual_scores_require_oracle_for_synthetic_data(self):
        records = [
            {"unit_id": "x", "treatment": 0, "outcome": 1.0,
             "assignment_probability": 0.5,
             "predicted_potential_outcome_0": 1.0,
             "predicted_potential_outcome_1": 2.0},
            {"unit_id": "y", "treatment": 1, "outcome": 2.0,
             "assignment_probability": 0.5,
             "predicted_potential_outcome_0": 1.0,
             "predicted_potential_outcome_1": 2.0},
        ]
        with self.assertRaisesRegex(CausalEvaluationError, "oracle"):
            evaluate_wmc03_trial(records, assignment_design="randomized")


if __all__ if False else True:
    unittest.main()
