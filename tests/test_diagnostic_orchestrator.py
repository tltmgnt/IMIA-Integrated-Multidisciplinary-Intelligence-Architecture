import hashlib
import unittest
from datetime import datetime, timezone

from imia.reproduction_engine import ReproductionEngine
from imia.diagnostic_orchestrator import (
    DiagnosticExperimentOrchestrator, DiagnosticPlanError,
)


def sha(value):
    import json
    raw = json.dumps(value, sort_keys=True, separators=(",", ":"),
                     allow_nan=False).encode()
    return "sha256:" + hashlib.sha256(raw).hexdigest()


class DiagnosticOrchestrationTests(unittest.TestCase):
    def setUp(self):
        self.engine = ReproductionEngine()
        self.orchestrator = DiagnosticExperimentOrchestrator(self.engine)
        self.manifest = {
            "experiment_id": "exp-1", "claim_id": "claim-1",
            "code_digest": sha("code"), "dataset_digest": sha("data"),
            "environment_digest": sha("env"),
        }
        self.protocol = {"design": "one-variable-at-a-time", "version": 1}
        self.when = datetime(2026, 1, 1, tzinfo=timezone.utc)

    def tearDown(self):
        self.orchestrator.close()
        self.engine.close()

    def test_runs_each_variant_and_binds_protocol(self):
        calls = []
        def runner(manifest):
            calls.append(manifest)
            return {"value": manifest["diagnostic_assignment"]["test_value"]}
        variants = [
            {"variable": "temperature", "baseline_value": 20, "test_value": 21,
             "expected_output_digest": sha({"value": 21})},
            {"variable": "pressure", "baseline_value": 1, "test_value": 2,
             "expected_output_digest": sha({"value": 2})},
        ]
        result = self.orchestrator.run_plan(
            self.manifest, self.protocol, variants, runner,
            executor_id="test-runner", now=self.when)
        self.assertEqual(result["experiment_count"], 2)
        self.assertEqual(len(calls), 2)
        self.assertTrue(all(c["diagnostic_assignment"]["changed_variable_count"] == 1
                            for c in calls))
        self.assertTrue(all(c["diagnostic_protocol_digest"] == result["protocol_digest"]
                            for c in calls))
        self.assertEqual(result["hypothesis_update"]["causation_established"], False)

    def test_failed_result_recommends_revalidation_without_invalidation(self):
        result = self.orchestrator.run_plan(
            self.manifest, self.protocol,
            [{"variable": "temperature", "baseline_value": 20, "test_value": 30,
              "expected_output_digest": sha({"value": "expected"})}],
            lambda _: {"value": "different"}, executor_id="runner", now=self.when)
        self.assertEqual(result["results"][0]["interpretation"],
                         "CONTRADICTS_EXPECTED_BEHAVIOR")
        self.assertTrue(result["revalidation_recommendation"]["recommended"])
        self.assertFalse(result["revalidation_recommendation"]["automatic_claim_invalidation"])

    def test_runner_error_is_preserved_as_inconclusive(self):
        def broken(_):
            raise RuntimeError("runner unavailable")
        result = self.orchestrator.run_plan(
            self.manifest, self.protocol,
            [{"variable": "x", "baseline_value": 0, "test_value": 1,
              "expected_output_digest": sha({"x": 1})}],
            broken, executor_id="runner", now=self.when)
        self.assertEqual(result["results"][0]["interpretation"], "INCONCLUSIVE")
        self.assertIn("runner unavailable", result["results"][0]["error"])

    def test_rejects_duplicate_variables(self):
        variants = [
            {"variable": "x", "baseline_value": 0, "test_value": 1,
             "expected_output_digest": sha(1)},
            {"variable": "x", "baseline_value": 0, "test_value": 2,
             "expected_output_digest": sha(2)},
        ]
        with self.assertRaises(DiagnosticPlanError):
            self.orchestrator.run_plan(self.manifest, self.protocol, variants,
                                       lambda _: {}, executor_id="runner")

    def test_rejects_unchanged_assignment(self):
        with self.assertRaises(DiagnosticPlanError):
            self.orchestrator.run_plan(
                self.manifest, self.protocol,
                [{"variable": "x", "baseline_value": 1, "test_value": 1,
                  "expected_output_digest": sha(1)}],
                lambda _: {}, executor_id="runner")

    def test_rejects_missing_expected_output_digest(self):
        with self.assertRaises(DiagnosticPlanError):
            self.orchestrator.run_plan(
                self.manifest, self.protocol,
                [{"variable": "x", "baseline_value": 0, "test_value": 1,
                  "expected_output_digest": "bad"}],
                lambda _: {}, executor_id="runner")

    def test_session_is_retrievable_and_ledger_verifies(self):
        result = self.orchestrator.run_plan(
            self.manifest, self.protocol,
            [{"variable": "x", "baseline_value": 0, "test_value": 1,
              "expected_output_digest": sha({"x": 1})}],
            lambda _: {"x": 1}, executor_id="runner", now=self.when)
        fetched = self.orchestrator.get_session(result["session_id"])
        self.assertEqual(fetched["session_id"], result["session_id"])
        self.assertTrue(self.orchestrator.verify_ledger()["valid"])
        self.assertEqual(self.engine.verify_ledger()["records_checked"], 1)

    def test_temporal_registry_is_not_mutated_automatically(self):
        result = self.orchestrator.run_plan(
            self.manifest, self.protocol,
            [{"variable": "x", "baseline_value": 0, "test_value": 1,
              "expected_output_digest": sha({"x": 1})}],
            lambda _: {"x": 1}, executor_id="runner", now=self.when)
        self.assertFalse(result["revalidation_recommendation"]["temporal_registry_mutated"])


if __name__ == "__main__":
    unittest.main()
