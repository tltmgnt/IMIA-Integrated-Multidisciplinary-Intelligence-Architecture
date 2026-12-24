"""Tests for WMC-02 action-conditioning evaluation."""
import unittest

from imia.action_conditioning import (
    aggregate_action_conditioning_trials,
    evaluate_action_conditioning_trial,
)
from imia.world_model_challenge import WorldModelChallengeError


def trial(trial_id="a1", seed=11, split="test"):
    return {
        "trial_id": trial_id, "model_id": "wm", "model_version": "0.2",
        "seed": seed, "dataset_split": split,
        "action_conditioned_prediction": {"x": 1.1, "v": 2.1},
        "zero_action_prediction": {"x": 1.8, "v": 2.8},
        "shuffled_action_prediction": {"x": 2.4, "v": 3.4},
        "observed_next_state": {"x": 1.0, "v": 2.0},
        "action_shuffle_method": "within_batch_permutation",
        "action_permutation_seed": 991,
    }


class ActionConditioningTests(unittest.TestCase):
    def test_conditioned_prediction_compared_to_both_controls(self):
        result = evaluate_action_conditioning_trial(trial())
        self.assertAlmostEqual(result["action_conditioned_mae"], 0.1)
        self.assertAlmostEqual(result["zero_action_mae"], 0.8)
        self.assertAlmostEqual(result["shuffled_action_mae"], 1.4)
        self.assertTrue(result["beats_zero_action"])
        self.assertTrue(result["beats_shuffled_action"])

    def test_aggregation_preserves_trials_and_seed_count(self):
        result = aggregate_action_conditioning_trials([trial("a1", 11), trial("a2", 12)])
        self.assertEqual(result["trial_count"], 2)
        self.assertEqual(result["distinct_seed_count"], 2)
        self.assertEqual(result["beats_shuffled_action_count"], 2)
        self.assertEqual(len(result["trials"]), 2)

    def test_training_split_rejected(self):
        with self.assertRaises(WorldModelChallengeError):
            evaluate_action_conditioning_trial(trial(split="train"))

    def test_identity_shuffle_rejected(self):
        bad = trial()
        bad["action_shuffle_method"] = "identity"
        with self.assertRaises(WorldModelChallengeError):
            evaluate_action_conditioning_trial(bad)

    def test_invalid_permutation_seed_rejected(self):
        bad = trial()
        bad["action_permutation_seed"] = -1
        with self.assertRaises(WorldModelChallengeError):
            evaluate_action_conditioning_trial(bad)

    def test_feature_mismatch_rejected(self):
        bad = trial()
        bad["shuffled_action_prediction"] = {"x": 1.0}
        with self.assertRaises(WorldModelChallengeError):
            evaluate_action_conditioning_trial(bad)

    def test_duplicate_trial_ids_rejected(self):
        with self.assertRaises(WorldModelChallengeError):
            aggregate_action_conditioning_trials([trial(), trial()])


if __name__ == "__main__":
    unittest.main()
