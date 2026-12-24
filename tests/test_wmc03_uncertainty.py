"""Tests for WMC-03 uncertainty and randomization inference."""
import unittest

from imia.wmc03_uncertainty import (
    evaluate_wmc03_uncertainty,
    evaluate_wmc03_with_uncertainty,
)
from imia.wmc_causal import CausalEvaluationError


def trial(n=8):
    rows = []
    for i in range(n):
        z = i % 2
        y0 = float(i // 2)
        y1 = y0 + 2.0
        rows.append({
            "unit_id": f"unit-{i}",
            "treatment": z,
            "outcome": y1 if z else y0,
            "assignment_probability": 0.5,
        })
    return rows


class WMC03UncertaintyTests(unittest.TestCase):
    def test_exact_randomization_inference_and_wald_interval(self):
        result = evaluate_wmc03_uncertainty(trial())
        self.assertEqual(result["randomization_inference"]["method"],
                         "EXACT_FISHER_SHARP_NULL_INDEPENDENT_BERNOULLI")
        self.assertEqual(result["randomization_inference"]["assignments_evaluated"], 256)
        self.assertAlmostEqual(result["estimate_recomputed"], 2.0)
        self.assertGreaterEqual(result["confidence_interval"]["upper"],
                                result["confidence_interval"]["lower"])
        self.assertFalse(result["scientific_claim"])

    def test_combined_evaluation_cross_checks_primary_estimator(self):
        result = evaluate_wmc03_with_uncertainty(trial())
        self.assertEqual(result["internal_estimator_cross_check"]["status"], "MATCH")
        self.assertFalse(result["internal_estimator_cross_check"]["independent_reproduction"])
        self.assertEqual(len(result["trial_records_sha256"]), 64)
        self.assertEqual(result["researchos_submission_status"], "NOT_SUBMITTED")

    def test_monte_carlo_is_seed_reproducible(self):
        records = trial(20)
        first = evaluate_wmc03_uncertainty(records, exact_enumeration_limit=10,
                                           monte_carlo_draws=500, seed=77)
        second = evaluate_wmc03_uncertainty(records, exact_enumeration_limit=10,
                                            monte_carlo_draws=500, seed=77)
        self.assertEqual(first["randomization_inference"]["two_sided_p_value"],
                         second["randomization_inference"]["two_sided_p_value"])
        self.assertEqual(first["randomization_inference"]["method"],
                         "MONTE_CARLO_FISHER_SHARP_NULL_INDEPENDENT_BERNOULLI")

    def test_duplicate_ids_and_invalid_propensities_fail_closed(self):
        records = trial()
        records[1]["unit_id"] = records[0]["unit_id"]
        with self.assertRaises(CausalEvaluationError):
            evaluate_wmc03_uncertainty(records)
        records = trial()
        records[0]["assignment_probability"] = 1.0
        with self.assertRaises(CausalEvaluationError):
            evaluate_wmc03_uncertainty(records)

    def test_both_arms_required(self):
        records = trial()
        for record in records:
            record["treatment"] = 1
        with self.assertRaises(CausalEvaluationError):
            evaluate_wmc03_uncertainty(records)


if __name__ == "__main__":
    unittest.main()
