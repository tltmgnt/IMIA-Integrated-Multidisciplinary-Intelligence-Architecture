import unittest
from datetime import datetime, timezone
from imia.autonomous_experimental_design import ExperimentalDesignEngine, ExperimentalDesignError, PLAN_STATE


def upstream():
    return {"schema": "imia.autonomous-causal-discovery/1.0", "report_id": "m36-report-001"}


def hypothesis(status="UNVERIFIED_HYPOTHESIS"):
    return {"hypothesis_id": "h1", "statement": "Intervention X changes outcome Y.", "status": status}


def design(**kw):
    d = {"design_id": "d1", "design_type": "RANDOMIZED_CONTROLLED", "primary_outcome": "outcome_y",
         "duration": "8 weeks", "estimated_cost": 1200,
         "arms": [{"arm_id": "control", "role": "CONTROL"},
                  {"arm_id": "treatment", "role": "TREATMENT", "intervention_id": "intervention_x"}]}
    d.update(kw)
    return d


class ExperimentalDesignTests(unittest.TestCase):
    def setUp(self):
        self.engine = ExperimentalDesignEngine()
        self.now = datetime(2026, 12, 22, tzinfo=timezone.utc)

    def build(self, designs=None, constraints=None, hypotheses=None):
        return self.engine.design_experiment(campaign_id="campaign-1", causal_report=upstream(),
            candidate_hypotheses=hypotheses or [hypothesis()], candidate_designs=designs or [design()],
            constraints=constraints or {"max_cost": 2000}, now=self.now)

    def test_report_and_proposed_not_executed_state(self):
        r = self.build()
        self.assertEqual(r["schema"], "imia.autonomous-experimental-design/1.0")
        self.assertEqual(r["execution"]["state"], PLAN_STATE)
        self.assertFalse(r["execution"]["executed"])

    def test_upstream_digest_binding(self):
        r = self.build()
        self.assertEqual(r["upstream"]["causal_discovery_report_id"], "m36-report-001")
        self.assertEqual(len(r["upstream"]["causal_discovery_report_digest"]), 64)

    def test_rejects_wrong_upstream_schema(self):
        with self.assertRaises(ExperimentalDesignError):
            self.engine.design_experiment(campaign_id="c", causal_report={}, candidate_hypotheses=[hypothesis()],
                candidate_designs=[design()], constraints={})

    def test_only_unverified_hypotheses_allowed(self):
        with self.assertRaises(ExperimentalDesignError):
            self.build(hypotheses=[hypothesis("SUPPORTED")])

    def test_requires_control_and_treatment(self):
        with self.assertRaises(ExperimentalDesignError):
            self.build([design(arms=[{"arm_id": "only", "role": "TREATMENT"}])])

    def test_rejects_duplicate_arm_ids(self):
        with self.assertRaises(ExperimentalDesignError):
            self.build([design(arms=[{"arm_id": "x", "role": "CONTROL"},
                                     {"arm_id": "x", "role": "TREATMENT"}])])

    def test_cost_constraint(self):
        r = self.build([design(estimated_cost=3000), design(design_id="d2", estimated_cost=1000)],
                       {"max_cost": 2000})
        self.assertEqual(r["eligible_design_ids"], ["d2"])
        self.assertFalse(r["candidate_designs"][0]["eligible"])

    def test_prohibited_intervention(self):
        d = design()
        d["arms"][1]["intervention_id"] = "unsafe_x"
        with self.assertRaises(ExperimentalDesignError):
            self.build([d], {"prohibited_interventions": ["unsafe_x"]})

    def test_design_type_allowlist(self):
        with self.assertRaises(ExperimentalDesignError):
            self.build([design()], {"allowed_design_types": ["OBSERVATIONAL"]})

    def test_sample_size_calculation(self):
        r = self.engine.calculate_two_arm_sample_size(standard_deviation=10,
            minimum_detectable_difference=5, alpha=0.05, power=0.8)
        self.assertGreater(r["n_treatment"], 0)
        self.assertEqual(r["n_treatment"], r["n_control"])

    def test_sample_size_invalid_alpha(self):
        with self.assertRaises(ExperimentalDesignError):
            self.engine.calculate_two_arm_sample_size(standard_deviation=1,
                minimum_detectable_difference=1, alpha=1)

    def test_unequal_allocation(self):
        r = self.engine.calculate_two_arm_sample_size(standard_deviation=10,
            minimum_detectable_difference=5, allocation_ratio=2)
        self.assertEqual(r["n_control"], 2 * r["n_treatment"])

    def test_information_gain_positive(self):
        s = [{"probability": 0.5, "posterior": {"H1": 0.9, "H2": 0.1}},
             {"probability": 0.5, "posterior": {"H1": 0.1, "H2": 0.9}}]
        r = self.engine.expected_information_gain(s)
        self.assertGreater(r["expected_information_gain_nats"], 0)
        self.assertEqual(r["status"], "MODEL_BASED_EXPECTATION_NOT_OBSERVATION")

    def test_information_gain_rejects_unnormalized(self):
        with self.assertRaises(ExperimentalDesignError):
            self.engine.expected_information_gain([{"probability": 1, "posterior": {"H1": 0.2, "H2": 0.2}}])

    def test_information_gain_rejects_bad_scenario_weights(self):
        with self.assertRaises(ExperimentalDesignError):
            self.engine.expected_information_gain([
                {"probability": 0.5, "posterior": {"H1": 1}},
                {"probability": 0.6, "posterior": {"H1": 1}}])

    def test_no_automatic_selection_or_ranking(self):
        r = self.build([design(), design(design_id="d2")])
        self.assertIsNone(r["selection"]["selected_design_id"])
        self.assertIsNone(r["selection"]["ranking"])

    def test_simulation_never_becomes_observation(self):
        r = self.build([design(simulated_results={"effect": 99})])
        self.assertFalse(r["execution"]["observations_ingested"])
        self.assertFalse(r["execution"]["simulated_results_accepted_as_observations"])

    def test_reproducibility_checklist(self):
        r = self.build()
        self.assertTrue(r["reproducibility"]["preregistration_required"])
        self.assertTrue(r["reproducibility"]["randomization_seed_recording_required"])

    def test_append_only_ledger(self):
        self.build()
        self.build([design(design_id="d2")])
        self.assertTrue(self.engine.verify_ledger()["valid"])
        self.assertEqual(self.engine.verify_ledger()["records"], 2)

    def test_ledger_rejects_update_and_delete(self):
        self.build()
        with self.assertRaises(Exception):
            self.engine.db.execute("UPDATE experimental_design_reports SET report_json='{}'")
        self.engine.db.rollback()
        with self.assertRaises(Exception):
            self.engine.db.execute("DELETE FROM experimental_design_reports")
        self.engine.db.rollback()

    def test_rejects_naive_datetime(self):
        with self.assertRaises(ExperimentalDesignError):
            self.engine.design_experiment(campaign_id="c", causal_report=upstream(),
                candidate_hypotheses=[hypothesis()], candidate_designs=[design()], constraints={},
                now=datetime(2026, 1, 1))


if __name__ == "__main__":
    unittest.main()
