import unittest

from imia.jepa_world_model import LinearJEPAWorldModel, WorldModelTrainingError


class LinearJEPAWorldModelTests(unittest.TestCase):
    @staticmethod
    def samples():
        return [
            {"observation": [float(x)], "action": [1.0], "next_observation": [float(x + 1)]}
            for x in range(1, 9)
        ]

    def test_training_updates_parameters_and_steps(self):
        model = LinearJEPAWorldModel(1, 1, 2, seed=11)
        before = model.model_sha256()
        report = model.train(self.samples(), epochs=80, learning_rate=0.003, ema_decay=0.9)
        self.assertNotEqual(before, model.model_sha256())
        self.assertEqual(report["training_steps"], 80 * len(self.samples()))
        self.assertTrue(report["final_latent_mse"] < report["initial_latent_mse"])

    def test_held_out_evaluation_returns_finite_metrics(self):
        model = LinearJEPAWorldModel(1, 1, 2, seed=3)
        model.train(self.samples(), epochs=30, learning_rate=0.002)
        report = model.evaluate(self.samples()[:2])
        self.assertEqual(report["sample_count"], 2)
        self.assertGreaterEqual(report["latent_mse"], 0)
        self.assertGreaterEqual(report["mean_cosine_similarity"], -1)
        self.assertLessEqual(report["mean_cosine_similarity"], 1)

    def test_action_ablation_is_reported_separately(self):
        model = LinearJEPAWorldModel(1, 1, 2)
        model.train(self.samples(), epochs=20, learning_rate=0.002)
        result = model.action_ablation(self.samples())
        self.assertIn("action_conditioned_latent_mse", result)
        self.assertIn("action_ablated_latent_mse", result)
        self.assertIn("causal", result["interpretation"])

    def test_dimension_mismatch_fails_closed(self):
        model = LinearJEPAWorldModel(1, 1, 2)
        with self.assertRaises(WorldModelTrainingError):
            model.predict_latent([1.0, 2.0], [1.0])

    def test_nonfinite_training_data_rejected(self):
        model = LinearJEPAWorldModel(1, 1, 2)
        with self.assertRaises(WorldModelTrainingError):
            model.train([{"observation": [float("nan")], "action": [1.0], "next_observation": [2.0]}])

    def test_assurance_record_matches_researchos_contract(self):
        model = LinearJEPAWorldModel(1, 1, 2)
        model.train(self.samples(), epochs=5)
        metrics = model.evaluate(self.samples()[:2])
        record = model.assurance_record(metrics)
        self.assertEqual(record["engine_schema"], "imia.jepa-inspired-world-model/1.0")
        self.assertEqual(record["training_steps"], 5 * len(self.samples()))
        self.assertEqual(record["held_out_metrics"]["sample_count"], 2)
        self.assertNotIn("model_sha256", record)

    def test_assurance_record_rejects_invalid_metrics(self):
        model = LinearJEPAWorldModel(1, 1, 2)
        with self.assertRaises(WorldModelTrainingError):
            model.assurance_record({"mean_cosine_similarity": 2, "latent_mse": 0, "sample_count": 1})

    def test_model_digest_is_stable_without_mutation(self):
        model = LinearJEPAWorldModel(1, 1, 2)
        self.assertEqual(model.model_sha256(), model.model_sha256())


if __name__ == "__main__":
    unittest.main()
