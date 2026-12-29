import unittest
from datetime import datetime, timezone, timedelta

from imia.alr import (
    HumanAuthorization,
    SimulatedLabAdapter,
    build_experiment_spec,
    execute_experiment,
    plan_research_cycle,
    validate_execution_record,
    validate_physical_authorization,
)


def spec(review="not_reviewed", risk="low"):
    value = build_experiment_spec(
        experiment_id="exp-1",
        title="Temperature response pilot",
        objective="Compare candidate response curves under a bounded protocol.",
        sample_ids=["sample-a"],
        instruments=["simulated-spectrometer"],
        protocol=[{"step": 1, "action": "equilibrate"}],
        measurements=[{"name": "response", "unit": "arbitrary_unit"}],
    )
    value["safety"]["review_status"] = review
    value["risk_level"] = risk
    return value


class AutonomousLabResearchTests(unittest.TestCase):
    def test_specification_is_portable_and_validated(self):
        value = spec()
        self.assertEqual(value["schema"], "imia.alr-experiment/1.0")

    def test_invalid_specification_is_rejected(self):
        value = spec()
        value["sample_ids"] = []
        with self.assertRaises(ValueError):
            execute_experiment(value, SimulatedLabAdapter())

    def test_cycle_ranks_but_does_not_execute(self):
        hypotheses = [
            {"hypothesis_id": "h1", "prior": 0.5},
            {"hypothesis_id": "h2", "prior": 0.5},
        ]
        likelihoods = {
            "h1": {"positive": 0.9, "negative": 0.1},
            "h2": {"positive": 0.2, "negative": 0.8},
        }
        plan = plan_research_cycle(
            research_question="Which hypothesis best explains the response?",
            hypotheses=hypotheses,
            experiments=[{"specification": spec(), "likelihoods": likelihoods}],
        )
        self.assertEqual(plan["selected_experiment_id"], "exp-1")
        self.assertEqual(plan["execution_status"], "NOT_EXECUTED")
        self.assertFalse(plan["physical_execution_authorized"])

    def test_simulation_is_marked_synthetic_and_not_measured(self):
        record = execute_experiment(spec(), SimulatedLabAdapter())
        self.assertEqual(record["adapter_mode"], "simulation")
        self.assertTrue(record["adapter_result"]["synthetic"])
        self.assertEqual(
            record["adapter_result"]["measurements"][0]["status"],
            "NOT_MEASURED_IN_SIMULATION",
        )
        self.assertTrue(validate_execution_record(record)["valid"])

    def test_physical_execution_fails_without_authorization(self):
        class PhysicalAdapter:
            execution_mode = "physical"

            def execute(self, specification):
                raise AssertionError("must not dispatch without authorization")

        with self.assertRaises(PermissionError):
            execute_experiment(spec(review="approved"), PhysicalAdapter())

    def test_physical_authorization_is_bound_to_experiment_and_scope(self):
        value = spec(review="approved")
        now = datetime(2026, 1, 1, tzinfo=timezone.utc)
        approval = HumanAuthorization(
            authorization_id="approval-1",
            approved_by="reviewer",
            experiment_id="exp-1",
            approved_at=(now - timedelta(minutes=1)).isoformat(),
            expires_at=(now + timedelta(minutes=5)).isoformat(),
            scope="physical_lab_execution",
        )
        self.assertEqual(
            validate_physical_authorization(approval, value, now=now), []
        )
        wrong_scope = HumanAuthorization(
            authorization_id="approval-2",
            approved_by="reviewer",
            experiment_id="exp-1",
            approved_at=(now - timedelta(minutes=1)).isoformat(),
            expires_at=(now + timedelta(minutes=5)).isoformat(),
            scope="general",
        )
        self.assertTrue(validate_physical_authorization(wrong_scope, value, now=now))

    def test_high_risk_physical_experiment_is_blocked(self):
        value = spec(review="approved", risk="high")
        now = datetime.now(timezone.utc)
        approval = HumanAuthorization(
            "approval-3", "reviewer", "exp-1",
            (now - timedelta(minutes=1)).isoformat(),
            (now + timedelta(minutes=5)).isoformat(),
            "physical_lab_execution",
        )
        self.assertTrue(validate_physical_authorization(approval, value, now=now))

    def test_tampered_record_is_detected(self):
        record = execute_experiment(spec(), SimulatedLabAdapter())
        record["adapter_result"]["outcome"] = "tampered"
        self.assertFalse(validate_execution_record(record)["valid"])


if __name__ == "__main__":
    unittest.main()
