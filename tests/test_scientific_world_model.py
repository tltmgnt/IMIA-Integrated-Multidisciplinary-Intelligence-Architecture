import unittest

from imia.scientific_world_model import (
    LinearTransitionModel,
    ScientificWorldModelError,
    TransitionObservation,
    evaluate_competing_models,
    run_counterfactuals,
    simulate_uncertainty,
)


def model(model_id="m1", *, gain=1.0, noise=0.0):
    return LinearTransitionModel(
        model_id=model_id,
        version="1.0",
        state_variables=("temperature",),
        action_variables=("heater",),
        coefficients={"temperature": {"temperature": 1.0, "heater": gain}},
        intercept={"temperature": 0.0},
        process_noise_std={"temperature": noise},
    )


class ScientificWorldModelTests(unittest.TestCase):
    def test_explicit_state_transition(self):
        result = model().predict({"temperature": 20}, {"heater": 2})
        self.assertEqual(result, {"temperature": 22.0})

    def test_transition_rejects_missing_state_or_action(self):
        with self.assertRaises(ScientificWorldModelError):
            model().predict({"temperature": 20}, {})
        with self.assertRaises(ScientificWorldModelError):
            model().predict({}, {"heater": 2})

    def test_transition_rejects_non_finite_values(self):
        with self.assertRaises(ScientificWorldModelError):
            model().predict({"temperature": float("nan")}, {"heater": 1})

    def test_transition_rejects_invalid_noise(self):
        candidate = model(noise=-0.1)
        with self.assertRaises(ScientificWorldModelError):
            candidate.validate()

    def test_competing_models_are_compared_on_same_observations(self):
        observations = [
            TransitionObservation("t1", {"temperature": 20}, {"heater": 2}, {"temperature": 22}),
            TransitionObservation("t2", {"temperature": 10}, {"heater": 1}, {"temperature": 11}),
        ]
        result = evaluate_competing_models(
            [model("accurate", gain=1), model("weak", gain=0.5)], observations
        )
        self.assertEqual(result["ranking"][0]["model_id"], "accurate")
        self.assertEqual(result["ranking"][0]["mean_absolute_error"], 0)

    def test_competing_models_reject_duplicate_ids(self):
        with self.assertRaises(ScientificWorldModelError):
            evaluate_competing_models([model(), model()], [
                TransitionObservation("t1", {"temperature": 1}, {"heater": 1}, {"temperature": 2})
            ])

    def test_counterfactuals_share_initial_state_and_are_labelled_predictions(self):
        result = run_counterfactuals(
            model(), {"temperature": 20},
            {"heater_off": {"heater": 0}, "heater_on": {"heater": 2}},
        )
        self.assertEqual(result["scenarios"][0]["predicted_next_state"]["temperature"], 20)
        self.assertEqual(result["scenarios"][1]["predicted_next_state"]["temperature"], 22)
        self.assertEqual(result["status"], "MODEL_CONDITIONAL_PREDICTIONS")
        self.assertIn("not observed", " ".join(result["limitations"]))

    def test_counterfactual_rejects_empty_scenarios(self):
        with self.assertRaises(ScientificWorldModelError):
            run_counterfactuals(model(), {"temperature": 20}, {})

    def test_uncertainty_simulation_is_reproducible(self):
        models = [model("a", gain=1, noise=0.1), model("b", gain=2, noise=0.2)]
        first = simulate_uncertainty(models, {"temperature": 20}, {"heater": 1}, samples=200, seed=9)
        second = simulate_uncertainty(models, {"temperature": 20}, {"heater": 1}, samples=200, seed=9)
        self.assertEqual(first, second)
        self.assertEqual(first["sample_count"], 200)
        feature = first["features"]["temperature"]
        self.assertGreater(feature["between_model_variance"], 0)
        self.assertGreater(feature["within_model_process_variance"], 0)
        self.assertLessEqual(feature["p05"], feature["median"])
        self.assertLessEqual(feature["median"], feature["p95"])

    def test_uncertainty_requires_matching_state_space(self):
        other = LinearTransitionModel(
            "other", "1", ("pressure",), ("heater",),
            {"pressure": {"pressure": 1, "heater": 1}},
            {"pressure": 0}, {"pressure": 0},
        )
        with self.assertRaises(ScientificWorldModelError):
            simulate_uncertainty([model(), other], {"temperature": 1}, {"heater": 1})

    def test_uncertainty_validates_sample_count(self):
        with self.assertRaises(ScientificWorldModelError):
            simulate_uncertainty([model()], {"temperature": 1}, {"heater": 1}, samples=1)


if __name__ == "__main__":
    unittest.main()
