import unittest
from imia.world_model_challenge import (
    CAMPAIGNS,
    WorldModelChallengeError,
    aggregate_trials,
    evaluate_action_conditioning,
    evaluate_prediction_trial,
    evaluate_state_prediction,
)


class WorldModelChallengeTests(unittest.TestCase):
    def test_exact_prediction_passes(self):
        result = evaluate_state_prediction({"x": 2}, {"x": 2}, tolerances={"x": 0})
        self.assertEqual(result["status"], "PASS_TOLERANCE")
        self.assertEqual(result["mean_absolute_error"], 0)

    def test_error_fails_tolerance(self):
        result = evaluate_state_prediction(
            {"x": 2, "y": 4}, {"x": 3, "y": 4}, tolerances={"x": .5, "y": 0}
        )
        self.assertEqual(result["status"], "FAIL_TOLERANCE")
        self.assertEqual(result["absolute_errors"]["x"], 1)

    def test_feature_mismatch_rejected(self):
        with self.assertRaises(WorldModelChallengeError):
            evaluate_state_prediction({"x": 1}, {"y": 1})

    def test_nonfinite_rejected(self):
        with self.assertRaises(WorldModelChallengeError):
            evaluate_state_prediction({"x": float("nan")}, {"x": 1})

    def test_bool_not_numeric(self):
        with self.assertRaises(WorldModelChallengeError):
            evaluate_state_prediction({"x": True}, {"x": 1})

    def test_negative_tolerance_rejected(self):
        with self.assertRaises(WorldModelChallengeError):
            evaluate_state_prediction({"x": 1}, {"x": 1}, tolerances={"x": -1})

    def test_training_split_rejected(self):
        trial = self.trial()
        trial["dataset_split"] = "train"
        with self.assertRaises(WorldModelChallengeError):
            evaluate_prediction_trial(trial)

    def test_trial_evaluation(self):
        self.assertEqual(
            evaluate_prediction_trial(self.trial())["evaluation"]["status"],
            "PASS_TOLERANCE",
        )

    def test_aggregate_counts_failures(self):
        a, b = self.trial(), self.trial()
        b["trial_id"], b["predicted_state"] = "trial-2", {"temperature": 10}
        summary = aggregate_trials([a, b])
        self.assertEqual(
            (summary["trial_count"], summary["passed_tolerance_count"],
             summary["failed_tolerance_count"]),
            (2, 1, 1),
        )

    def test_duplicate_ids_rejected(self):
        trial = self.trial()
        with self.assertRaises(WorldModelChallengeError):
            aggregate_trials([trial, trial])

    def test_six_campaigns_registered(self):
        self.assertEqual(set(CAMPAIGNS), {f"WMC-0{i}" for i in range(1, 7)})

    def test_action_conditioning_ablation_reports_predictive_gain(self):
        result = evaluate_action_conditioning(
            {"temperature": 21}, {"temperature": 19}, {"temperature": 21},
            tolerances={"temperature": 0},
        )
        self.assertTrue(result["action_conditioning_improves_prediction"])
        self.assertEqual(result["mae_improvement"], 2)

    @staticmethod
    def trial():
        return {
            "trial_id": "trial-1", "campaign_id": "WMC-02", "model_id": "baseline",
            "model_version": "0.0.1", "dataset_split": "test",
            "observation_before": {"temperature": 20}, "action": {"heater_power": .5},
            "predicted_state": {"temperature": 21}, "observed_state": {"temperature": 21},
            "tolerances": {"temperature": 0},
        }


if __name__ == "__main__":
    unittest.main()
