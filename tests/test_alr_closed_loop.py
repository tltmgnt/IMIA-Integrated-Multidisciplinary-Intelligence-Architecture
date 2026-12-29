import unittest

from imia.alr import build_experiment_spec
from imia.alr_closed_loop import (
    AnomalyPolicy,
    CandidateExperiment,
    ClosedLoopResearchEngine,
    InstrumentSimulator,
    SelectionPolicy,
    detect_anomalies,
    rank_candidates,
    replay_simulation,
)


def make_spec(experiment_id="exp-a", value=2.0):
    return build_experiment_spec(
        experiment_id=experiment_id,
        title="Synthetic response test",
        objective="Exercise a deterministic model only.",
        sample_ids=["sample-1"],
        instruments=["sim-instrument"],
        protocol=[{"step": 1, "action": "simulate"}],
        measurements=[{"name": "response", "unit": "arb"}],
        constraints={
            "simulation": {
                "parameter_name": "dose",
                "parameters": {"dose": value},
                "models": {"response": {"base": 1.0, "slope": 2.0, "noise": 0.0}},
            }
        },
    )


class ALRClosedLoopTests(unittest.TestCase):
    def test_simulator_is_deterministic_and_explicitly_synthetic(self):
        spec = make_spec()
        first = InstrumentSimulator().execute(spec)
        second = InstrumentSimulator().execute(spec)
        self.assertEqual(first, second)
        self.assertTrue(first["synthetic"])
        self.assertEqual(first["measurements"][0]["value"], 5.0)
        self.assertEqual(first["measurements"][0]["status"], "SYNTHETIC_SIMULATION_ONLY")

    def test_simulator_stops_after_emergency_stop(self):
        adapter = InstrumentSimulator()
        adapter.emergency_stop()
        self.assertFalse(adapter.health_check())
        with self.assertRaises(RuntimeError):
            adapter.execute(make_spec())

    def test_selector_respects_feasibility_cost_and_risk_limits(self):
        candidates = [
            CandidateExperiment(make_spec("best"), 0.9, cost=2, risk=0.1),
            CandidateExperiment(make_spec("blocked"), 1.0, cost=99, risk=0.1),
        ]
        result = rank_candidates(candidates, SelectionPolicy(max_cost=5, max_risk=0.5))
        self.assertEqual(result["selected_experiment_id"], "best")
        self.assertEqual(result["rejected"][0]["experiment_id"], "blocked")

    def test_anomaly_detector_fails_closed_on_out_of_range_and_nan(self):
        readings = [
            {"measurement_id": "m1", "name": "response", "value": 100.0},
            {"measurement_id": "m2", "name": "response", "value": float("nan")},
        ]
        result = detect_anomalies(readings, AnomalyPolicy({"response": (0.0, 10.0)}))
        self.assertEqual(len(result), 2)

    def test_replay_matches_deterministic_simulator(self):
        spec = make_spec()
        output = InstrumentSimulator().execute(spec)
        self.assertTrue(replay_simulation(spec, output)["reproduced"])

    def test_closed_loop_completes_and_does_not_promote_scientific_claim(self):
        candidates = [CandidateExperiment(make_spec(), 0.8)]
        result = ClosedLoopResearchEngine().run(candidates)
        self.assertEqual(result["status"], "ELIGIBLE_FOR_HUMAN_REVIEW")
        self.assertTrue(result["reproduction_passed"])
        self.assertFalse(result["claim_gate"]["scientific_claim_promoted"])
        self.assertTrue(result["ledger_verification"]["valid"])

    def test_closed_loop_suspends_on_anomaly(self):
        candidates = [CandidateExperiment(make_spec(), 0.8)]
        engine = ClosedLoopResearchEngine(anomaly_policy=AnomalyPolicy({"response": (0.0, 2.0)}))
        result = engine.run(candidates)
        self.assertEqual(result["status"], "INCONCLUSIVE_OR_SUSPENDED")
        self.assertEqual(result["iterations"][0]["disposition"], "SUSPENDED")
        self.assertEqual(result["ledger"][-1]["to"], "ABORTED")

    def test_adaptive_selector_uses_previous_simulated_measurement(self):
        candidates = [
            CandidateExperiment(make_spec("first", 2.0), 2.0),
            CandidateExperiment(make_spec("near", 3.0), 1.0),
            CandidateExperiment(make_spec("far", 4.0), 0.0),
        ]
        result = ClosedLoopResearchEngine(max_iterations=2).run(
            candidates,
            selection_policy=SelectionPolicy(
                feedback_metric="response", feedback_weight=1.0
            ),
        )
        self.assertEqual(result["iterations"][0]["experiment_id"], "first")
        self.assertEqual(result["iterations"][1]["experiment_id"], "far")
        self.assertEqual(result["iterations"][1]["feedback_used"]["response"], 5.0)

    def test_empty_feasible_set_aborts_before_execution(self):
        candidates = [CandidateExperiment(make_spec(), 0.8, feasible=False)]
        result = ClosedLoopResearchEngine().run(candidates)
        self.assertEqual(result["status"], "NO_ELIGIBLE_CANDIDATES")
        self.assertEqual(result["ledger"][-1]["to"], "ABORTED")


if __name__ == "__main__":
    unittest.main()
