"""Tests for the WMC-03 binary omitted-confounder sensitivity bound."""
import unittest

from imia.wmc03_sensitivity import (
    SensitivityAnalysisError,
    evaluate_binary_confounder_sensitivity,
)


class WMC03SensitivityTests(unittest.TestCase):
    def test_effect_sign_robust_when_bias_bound_is_small(self):
        result = evaluate_binary_confounder_sensitivity(
            2.0, max_outcome_effect=4.0,
            max_prevalence_imbalance=0.1,
            prevalence_grid=(0.0, 0.05, 0.1),
        )
        self.assertEqual(result["maximum_absolute_bias"], 0.4)
        self.assertTrue(result["sign_robust_under_declared_bound"])
        self.assertEqual(result["worst_case_effect_interval"], [1.6, 2.4])

    def test_effect_sign_not_robust_when_bias_bound_crosses_zero(self):
        result = evaluate_binary_confounder_sensitivity(
            0.5, max_outcome_effect=4.0,
            max_prevalence_imbalance=0.2,
        )
        self.assertFalse(result["sign_robust_under_declared_bound"])
        self.assertEqual(result["worst_case_effect_interval"], [-0.30000000000000004, 1.3])

    def test_invalid_bounds_fail_closed(self):
        with self.assertRaises(SensitivityAnalysisError):
            evaluate_binary_confounder_sensitivity(
                1.0, max_outcome_effect=2.0, max_prevalence_imbalance=1.1
            )


if __name__ == "__main__":
    unittest.main()
