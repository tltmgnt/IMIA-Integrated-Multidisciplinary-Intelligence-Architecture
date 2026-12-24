"""Tests for the WMC-03 randomized intervention evaluator."""
import unittest

from imia.wmc03_causal import CausalProtocolError, evaluate_wmc03


ASSUMPTIONS = [
    "random_assignment",
    "consistency",
    "positivity",
    "no_interference",
    "pre_treatment_covariates",
    "outcome_measurement_validity",
]


def protocol():
    return {
        "protocol_id": "synthetic-rct-v1",
        "estimand": "intention_to_treat",
        "assignment_mechanism": "randomized",
        "treatment_label": "treated",
        "control_label": "control",
        "outcome_name": "outcome",
        "covariates": ["baseline"],
        "randomization_unit": "unit",
        "assumptions": ASSUMPTIONS,
        "negative_control_outcome": "negative_control",
    }


def records():
    rows = []
    for i in range(8):
        assignment = "treated" if i % 2 == 0 else "control"
        baseline = float(i)
        received = assignment == "treated"
        rows.append({
            "unit_id": f"unit-{i}",
            "assignment": assignment,
            "treatment_received": received,
            "outcome": baseline * 0.1 + (2.0 if received else 0.0),
            "negative_control_outcome": baseline * 0.2,
            "intervention_fidelity": 1.0,
            "baseline": baseline,
        })
    return rows


class WMC03CausalTests(unittest.TestCase):
    def test_randomized_trial_emits_conditional_itt_record(self):
        result = evaluate_wmc03(protocol(), records())
        self.assertAlmostEqual(result["intention_to_treat_difference_in_means"], 2.0)
        self.assertEqual(result["campaign_id"], "WMC-03")
        self.assertEqual(result["causal_interpretation_status"], "CONDITIONAL_ON_DESIGN_AND_ASSUMPTIONS")
        self.assertFalse(result["solution_or_scientific_claim"])
        self.assertEqual(len(result["protocol_sha256"]), 64)
        self.assertEqual(len(result["dataset_sha256"]), 64)

    def test_observational_assignment_is_rejected(self):
        spec = protocol()
        spec["assignment_mechanism"] = "observational"
        with self.assertRaises(CausalProtocolError):
            evaluate_wmc03(spec, records())

    def test_missing_identification_assumption_fails_closed(self):
        spec = protocol()
        spec["assumptions"] = ["random_assignment"]
        with self.assertRaises(CausalProtocolError):
            evaluate_wmc03(spec, records())

    def test_duplicate_units_are_rejected(self):
        rows = records()
        rows[1]["unit_id"] = rows[0]["unit_id"]
        with self.assertRaises(CausalProtocolError):
            evaluate_wmc03(protocol(), rows)

    def test_low_intervention_fidelity_is_rejected(self):
        rows = records()
        rows[0]["intervention_fidelity"] = 0.1
        with self.assertRaises(CausalProtocolError):
            evaluate_wmc03(protocol(), rows)

    def test_missing_negative_control_fails_closed(self):
        rows = records()
        del rows[0]["negative_control_outcome"]
        with self.assertRaises(CausalProtocolError):
            evaluate_wmc03(protocol(), rows)

    def test_no_treatment_group_is_rejected(self):
        rows = records()
        for row in rows:
            row["assignment"] = "control"
        with self.assertRaises(CausalProtocolError):
            evaluate_wmc03(protocol(), rows)


if __name__ == "__main__":
    unittest.main()
