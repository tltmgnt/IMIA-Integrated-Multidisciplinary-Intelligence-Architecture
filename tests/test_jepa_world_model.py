"""Tests for the optional JEPA-inspired world-model baseline."""
import tempfile
import unittest
from pathlib import Path

try:
    import torch
except ImportError:
    torch = None

from imia.jepa_world_model import (
    JEPAInspiredWorldModel,
    WorldModelConfig,
    WorldModelTrainingError,
)


@unittest.skipIf(torch is None, "install imia-omega[world-model] to run model tests")
class JEPAInspiredWorldModelTests(unittest.TestCase):
    def setUp(self):
        torch.manual_seed(7)
        self.config = WorldModelConfig(
            observation_dim=4, action_dim=2, latent_dim=3, hidden_dim=16
        )
        self.model = JEPAInspiredWorldModel(self.config, seed=7)
        self.obs = torch.randn(12, 4)
        self.actions = torch.randn(12, 2)
        self.next_obs = self.obs * 0.7 + torch.cat(
            (self.actions, self.actions), dim=1
        ) * 0.2

    def test_training_updates_parameters_and_step_count(self):
        before = [p.detach().clone() for p in self.model.encoder.parameters()]
        result = self.model.train_step(self.obs, self.actions, self.next_obs)
        self.assertEqual(result["training_steps"], 1)
        self.assertGreaterEqual(result["loss"], 0.0)
        self.assertTrue(any(
            not torch.equal(a, b) for a, b in zip(before, self.model.encoder.parameters())
        ))

    def test_target_encoder_has_no_gradients(self):
        self.model.train_step(self.obs, self.actions, self.next_obs)
        self.assertTrue(all(p.grad is None for p in self.model.target_encoder.parameters()))

    def test_action_is_required_for_prediction(self):
        prediction = self.model.predict_latent(self.obs, self.actions)
        changed = self.model.predict_latent(self.obs, self.actions + 1.0)
        self.assertEqual(tuple(prediction.shape), (12, 3))
        self.assertFalse(torch.allclose(prediction, changed))

    def test_evaluation_does_not_update_training_step(self):
        result = self.model.evaluate(self.obs, self.actions, self.next_obs)
        self.assertEqual(result["sample_count"], 12)
        self.assertEqual(self.model.training_steps, 0)

    def test_action_ablation_reports_conditioned_and_zero_action_metrics(self):
        result = self.model.action_ablation(self.obs, self.actions, self.next_obs)
        self.assertIn("latent_mse", result["action_conditioned"])
        self.assertIn("latent_mse", result["action_ablated"])
        self.assertIn("causal", result["interpretation"])

    def test_assurance_record_matches_researchos_contract(self):
        self.model.train_step(self.obs, self.actions, self.next_obs)
        metrics = self.model.evaluate(self.obs, self.actions, self.next_obs)
        record = self.model.assurance_record(metrics)
        self.assertEqual(record["engine_schema"], "imia.jepa-inspired-world-model/1.0")
        self.assertEqual(record["training_steps"], 1)
        self.assertEqual(record["held_out_metrics"]["sample_count"], 12)

    def test_assurance_record_requires_training(self):
        metrics = self.model.evaluate(self.obs, self.actions, self.next_obs)
        with self.assertRaises(WorldModelTrainingError):
            self.model.assurance_record(metrics)

    def test_checkpoint_round_trip_and_digest(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "world-model.pt"
            saved = self.model.save_checkpoint(path)
            loaded = JEPAInspiredWorldModel.load_checkpoint(path)
            self.assertEqual(len(saved["sha256"]), 64)
            self.assertEqual(
                self.model.predict_latent(self.obs, self.actions).tolist(),
                loaded.predict_latent(self.obs, self.actions).tolist(),
            )

    def test_invalid_batch_rejected(self):
        with self.assertRaises(WorldModelTrainingError):
            self.model.train_step(self.obs, self.actions[:, :1], self.next_obs)


if __name__ == "__main__":
    unittest.main()
