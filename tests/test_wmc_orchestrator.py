"""Tests for WMC campaign orchestration; PyTorch is an optional dependency."""
import tempfile
import unittest
from pathlib import Path

try:
    import torch
except ImportError:
    torch = None

from imia.jepa_world_model import WorldModelConfig
from imia.wmc_orchestrator import (
    CampaignOrchestrationError,
    run_wmc_campaigns,
)


@unittest.skipIf(torch is None, "install imia-omega[world-model] to run orchestration tests")
class WMCCampaignOrchestratorTests(unittest.TestCase):
    def setUp(self):
        torch.manual_seed(101)
        self.config = WorldModelConfig(
            observation_dim=4, action_dim=2, latent_dim=3, hidden_dim=16
        )
        self.dataset = self._dataset()

    @staticmethod
    def _dataset():
        def batch(prefix, count):
            obs = torch.randn(count, 4)
            actions = torch.randn(count, 2)
            next_obs = 0.65 * obs + 0.15 * torch.cat((actions, actions), dim=1)
            return {
                "observations": obs,
                "actions": actions,
                "next_observations": next_obs,
                "ids": [f"{prefix}-{i}" for i in range(count)],
            }
        splits = {name: batch(name, size) for name, size in (
            ("train", 16), ("validation", 8), ("test", 8)
        )}
        return {
            "train": {k: v for k, v in splits["train"].items() if k != "ids"},
            "validation": {k: v for k, v in splits["validation"].items() if k != "ids"},
            "test": {k: v for k, v in splits["test"].items() if k != "ids"},
            "split_ids": {name: splits[name]["ids"] for name in splits},
        }

    def test_runs_predictive_campaigns_and_blocks_unimplemented_tracks(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "run"
            report = run_wmc_campaigns(
                {"WMC-01": self.dataset, "WMC-02": self.dataset},
                output,
                config=self.config,
                seeds=(3, 5),
                training_steps=2,
            )
            self.assertEqual(report["counts"]["total_campaigns"], 6)
            self.assertEqual(report["counts"]["completed_predictive_experiments"], 2)
            self.assertEqual(report["counts"]["blocked_campaigns"], 4)
            self.assertEqual(report["counts"]["scientifically_validated_campaigns"], 0)
            self.assertFalse(report["solution_or_scientific_claim"])
            first = report["campaigns"][0]
            self.assertEqual(first["campaign_id"], "WMC-01")
            self.assertEqual(len(first["seeds"]), 2)
            self.assertEqual(first["seeds"][0]["training_steps"], 2)
            self.assertEqual(len(first["dataset_sha256"]), 64)
            self.assertEqual(first["researchos_submission_status"], "NOT_SUBMITTED")
            blocked = report["campaigns"][2:]
            self.assertEqual(
                [item["title"] for item in blocked],
                [
                    "Causal intervention design and identification",
                    "Long-horizon and hierarchical planning",
                    "Continual learning, adaptation, and forgetting",
                    "Autonomous scientific discovery and independent reproduction",
                ],
            )
            self.assertTrue(all(item["execution_status"] == "BLOCKED" for item in blocked))
            self.assertTrue(all(item["acceptance_status"] == "NOT_EVALUATED" for item in blocked))
            self.assertTrue((output / "results.json").is_file())
            self.assertTrue((output / "manifest.json").is_file())
            self.assertTrue((output / "WMC-01" / "seed-3" / "model.pt").is_file())

    def test_missing_campaign_dataset_is_explicitly_blocked(self):
        with tempfile.TemporaryDirectory() as directory:
            report = run_wmc_campaigns(
                {}, Path(directory) / "run", config=self.config, training_steps=1
            )
            self.assertEqual(report["campaigns"][0]["blockers"], ["CAMPAIGN_DATASET_NOT_SUPPLIED"])

    def test_overlapping_split_identifiers_fail_closed(self):
        broken = self._dataset()
        broken["split_ids"]["test"][0] = broken["split_ids"]["train"][0]
        with tempfile.TemporaryDirectory() as directory, self.assertRaises(CampaignOrchestrationError):
                run_wmc_campaigns(
                    {"WMC-01": broken}, Path(directory) / "run",
                    config=self.config, training_steps=1,
                )

    def test_mismatched_split_identifier_count_is_rejected(self):
        broken = self._dataset()
        broken["split_ids"]["test"].pop()
        with tempfile.TemporaryDirectory() as directory, self.assertRaises(CampaignOrchestrationError):
                run_wmc_campaigns(
                    {"WMC-01": broken}, Path(directory) / "run",
                    config=self.config, training_steps=1,
                )

    def test_unknown_campaign_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory, self.assertRaises(CampaignOrchestrationError):
                run_wmc_campaigns(
                    {"WMC-99": self.dataset}, Path(directory) / "run",
                    config=self.config, training_steps=1,
                )

    def test_existing_output_directory_is_not_overwritten(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "run"
            output.mkdir()
            with self.assertRaises(FileExistsError):
                run_wmc_campaigns({}, output, config=self.config, training_steps=1)


if __name__ == "__main__":
    unittest.main()
