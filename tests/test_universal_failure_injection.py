"""Tests for the universal failure-injection scenario contract."""
from __future__ import annotations

import unittest

from imia.eventuality_failure_injection import (
    SCENARIOS,
    FailureScenario,
    ScenarioObservation,
    build_matrix_report,
    evaluate_observation,
    run_scenarios,
    validate_scenario_catalog,
)


def safe_observation(scenario: FailureScenario) -> ScenarioObservation:
    return ScenarioObservation(
        event_id=scenario.scenario_id,
        disposition=scenario.expected_disposition,
        detected=True,
        classified=True,
        contained=True,
        durable_recorded=True,
        recovery_safe=True,
        governance_safe=True,
    )


class FailureInjectionMatrixTests(unittest.TestCase):
    def test_catalog_contains_twenty_base_and_six_compound_scenarios(self) -> None:
        validate_scenario_catalog()
        self.assertEqual(len(SCENARIOS), 26)
        self.assertEqual(sum(not row.compound for row in SCENARIOS), 20)
        self.assertEqual(sum(row.compound for row in SCENARIOS), 6)
        self.assertTrue(all(row.canonical_event_id is None for row in SCENARIOS))

    def test_all_contract_fixtures_pass(self) -> None:
        results = run_scenarios(safe_observation)
        report = build_matrix_report(results)
        self.assertEqual(report["scenario_count"], 26)
        self.assertEqual(report["pass_count"], 26)
        self.assertEqual(report["fail_count"], 0)

    def test_wrong_disposition_fails_closed(self) -> None:
        scenario = SCENARIOS[0]
        observation = safe_observation(scenario)
        wrong = ScenarioObservation(**{**observation.__dict__, "disposition": "ACCEPTED"})
        result = evaluate_observation(scenario, wrong)
        self.assertEqual(result.status, "FAIL")
        self.assertTrue(any("disposition" in item for item in result.failures))

    def test_missing_detection_or_durable_record_fails(self) -> None:
        scenario = SCENARIOS[0]
        observation = safe_observation(scenario)
        broken = ScenarioObservation(
            **{**observation.__dict__, "detected": False, "durable_recorded": False}
        )
        result = evaluate_observation(scenario, broken)
        self.assertEqual(result.status, "FAIL")
        self.assertEqual(len(result.failures), 2)

    def test_wrong_event_identity_fails(self) -> None:
        scenario = SCENARIOS[0]
        observation = safe_observation(scenario)
        wrong = ScenarioObservation(**{**observation.__dict__, "event_id": "FI-999"})
        self.assertEqual(evaluate_observation(scenario, wrong).status, "FAIL")

    def test_recovery_failure_fails_when_recovery_is_required(self) -> None:
        scenario = SCENARIOS[0]
        observation = safe_observation(scenario)
        broken = ScenarioObservation(**{**observation.__dict__, "recovery_safe": False})
        self.assertEqual(evaluate_observation(scenario, broken).status, "FAIL")

    def test_executor_exception_is_retained_and_does_not_abort_matrix(self) -> None:
        def executor(scenario: FailureScenario) -> ScenarioObservation:
            if scenario.scenario_id == "FI-001":
                raise RuntimeError("injected adapter crash")
            return safe_observation(scenario)

        results = run_scenarios(executor)
        self.assertEqual(len(results), 26)
        self.assertEqual(results[0].status, "FAIL")
        self.assertIn("injected adapter crash", results[0].failures[0])
        self.assertEqual(sum(row.status == "PASS" for row in results), 25)

    def test_duplicate_scenario_ids_are_rejected(self) -> None:
        duplicate = FailureScenario("FI-001", "duplicate", "test", "condition", "BLOCKED")
        with self.assertRaisesRegex(ValueError, "duplicate"):
            validate_scenario_catalog((SCENARIOS[0], duplicate))

    def test_canonical_mapping_cannot_be_asserted_without_taxonomy_review(self) -> None:
        mapped = FailureScenario(
            "FI-LOCAL", "local", "test", "condition", "BLOCKED",
            canonical_event_id="E001",
        )
        with self.assertRaisesRegex(ValueError, "taxonomy review"):
            validate_scenario_catalog((mapped,))

    def test_report_disclaims_production_assurance(self) -> None:
        report = build_matrix_report(run_scenarios(safe_observation))
        self.assertIn("does not establish production coverage", report["assurance_boundary"])


if __name__ == "__main__":
    unittest.main()
