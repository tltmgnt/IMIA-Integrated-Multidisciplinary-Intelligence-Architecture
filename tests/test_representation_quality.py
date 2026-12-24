"""Tests for WMC-01 representation-quality evaluation."""
import unittest

from imia.representation_quality import (
    aggregate_representation_trials,
    evaluate_representation_trial,
)
from imia.world_model_challenge import WorldModelChallengeError


def trial(trial_id="seed-1", seed=1, split="test"):
    return {
        "trial_id": trial_id, "model_id": "candidate", "model_version": "1.0",
        "seed": seed, "dataset_split": split,
        "predicted_state": {"position": 1.1, "velocity": 2.1},
        "persistence_baseline_state": {"position": 1.5, "velocity": 2.5},
        "shuffled_baseline_state": {"position": 3.0, "velocity": 4.0},
        "observed_state": {"position": 1.0, "velocity": 2.0},
        "tolerances": {"position": 0.2, "velocity": 0.2},
        "weights": {"position": 2.0, "velocity": 1.0},
    }


class RepresentationQualityTests(unittest.TestCase):
    def test_candidate_is_compared_with_both_baselines(self):
        result = evaluate_representation_trial(trial())
        self.assertAlmostEqual(result["model_mae"], 0.1)
        self.assertAlmostEqual(result["persistence_mae"], 0.5)
        self.assertAlmostEqual(result["shuffled_mae"], 2.0)
        self.assertAlmostEqual(result["skill_vs_persistence"], 0.8)
        self.assertAlmostEqual(result["required_feature_coverage"], 1.0)

    def test_aggregate_preserves_seed_results_and_descriptive_spread(self):
        result = aggregate_representation_trials([trial("seed-1", 1), trial("seed-2", 2)])
        self.assertEqual(result["trial_count"], 2)
        self.assertEqual(result["distinct_seed_count"], 2)
        self.assertEqual(len(result["trials"]), 2)
        self.assertAlmostEqual(result["metrics"]["model_mae"]["mean"], 0.1)
        self.assertAlmostEqual(result["metrics"]["model_mae"]["population_std"], 0.0)

    def test_train_split_is_rejected(self):
        with self.assertRaises(WorldModelChallengeError):
            evaluate_representation_trial(trial(split="train"))

    def test_missing_required_feature_is_rejected(self):
        with self.assertRaises(WorldModelChallengeError):
            evaluate_representation_trial(trial(), required_features=["position", "energy"])

    def test_feature_mismatch_is_rejected(self):
        bad = trial()
        bad["predicted_state"] = {"position": 1.1}
        with self.assertRaises(WorldModelChallengeError):
            evaluate_representation_trial(bad)

    def test_zero_error_baseline_has_undefined_skill_not_infinity(self):
        good = trial()
        good["persistence_baseline_state"] = dict(good["observed_state"])
        result = evaluate_representation_trial(good)
        self.assertIsNone(result["skill_vs_persistence"])

    def test_duplicate_trial_ids_are_rejected(self):
        with self.assertRaises(WorldModelChallengeError):
            aggregate_representation_trials([trial(), trial()])


if __name__ == "__main__":
    unittest.main()
