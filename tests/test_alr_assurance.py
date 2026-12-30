import unittest
from datetime import datetime, timezone, timedelta

from imia.alr_assurance import (
    CalibrationCertificate,
    ExecutionStateMachine,
    Measurement,
    MonitorPolicy,
    SensorReading,
    evaluate_monitoring_reading,
    validate_adapter_contract,
    validate_measurement,
)


NOW = datetime(2026, 6, 1, 12, 0, tzinfo=timezone.utc)


def certificate(**changes):
    values = dict(
        instrument_id="instrument-1",
        calibration_id="cal-1",
        calibrated_at=(NOW - timedelta(days=1)).isoformat(),
        expires_at=(NOW + timedelta(days=1)).isoformat(),
        status="valid",
        approved_by="metrology-reviewer",
        method="reference-standard-v1",
    )
    values.update(changes)
    return CalibrationCertificate(**values)


def measurement(**changes):
    values = dict(
        measurement_id="measurement-1",
        sample_id="sample-1",
        instrument_id="instrument-1",
        calibration_id="cal-1",
        name="temperature",
        value=21.5,
        unit="degC",
        uncertainty=0.2,
        captured_at=NOW.isoformat(),
        source_record_id="raw-record-1",
    )
    values.update(changes)
    return Measurement(**values)


class RuntimeAssuranceTests(unittest.TestCase):
    def test_measurement_requires_matching_valid_calibration(self):
        result = validate_measurement(
            measurement(), certificate(), expected_sample_ids={"sample-1"}, at=NOW
        )
        self.assertTrue(result["valid"])
        self.assertEqual(result["evidence_status"], "PROVENANCE_VALIDATED")

    def test_expired_or_mismatched_calibration_is_rejected(self):
        expired = certificate(expires_at=(NOW - timedelta(seconds=1)).isoformat())
        result = validate_measurement(measurement(), expired, at=NOW)
        self.assertFalse(result["valid"])
        self.assertTrue(any("expired" in error for error in result["errors"]))

    def test_sample_and_uncertainty_are_checked(self):
        result = validate_measurement(
            measurement(sample_id="unknown", uncertainty=-0.1),
            certificate(),
            expected_sample_ids={"sample-1"},
            at=NOW,
        )
        self.assertFalse(result["valid"])
        self.assertIn("measurement sample_id is not declared by the experiment", result["errors"])
        self.assertIn("measurement uncertainty must be non-negative", result["errors"])

    def test_nonfinite_measurement_is_rejected_without_digest_crash(self):
        result = validate_measurement(
            measurement(value=float("nan")), certificate(), at=NOW
        )
        self.assertFalse(result["valid"])
        self.assertIsNone(result["measurement_digest"])

    def test_malformed_monitor_policy_fails_closed_without_crashing(self):
        result = evaluate_monitoring_reading(
            SensorReading("sensor-1", "temperature", 20.0, "degC", NOW.isoformat()),
            MonitorPolicy("not-a-number", {"temperature": ("low", 80.0)}),
            now=NOW,
        )
        self.assertEqual(result["status"], "STOP_REQUIRED")
        self.assertIn("INVALID_FRESHNESS_POLICY", result["faults"])
        self.assertIn("INVALID_METRIC_LIMITS", result["faults"])

    def test_adapter_contract_is_static_and_requires_safety_methods(self):
        class Adapter:
            execution_mode = "simulation"
            adapter_id = "test-adapter"
            adapter_version = "1.0"

            def execute(self, specification):
                raise AssertionError("static conformance must not execute")

            def health_check(self):
                return True

            def emergency_stop(self):
                return None

        self.assertTrue(validate_adapter_contract(Adapter())["conformant"])

    def test_stale_or_tripped_monitoring_reading_requires_stop(self):
        result = evaluate_monitoring_reading(
            SensorReading("sensor-1", "temperature", 99.0, "degC",
                          (NOW - timedelta(minutes=5)).isoformat(), "tripped"),
            MonitorPolicy(10, {"temperature": (0.0, 80.0)}),
            now=NOW,
        )
        self.assertEqual(result["status"], "STOP_REQUIRED")
        self.assertIn("STALE_SENSOR_READING", result["faults"])
        self.assertIn("INTERLOCK_NOT_CLEAR", result["faults"])
        self.assertIn("ABOVE_LIMIT", result["faults"])
        self.assertFalse(result["automatic_hardware_action"])

    def test_monitoring_accepts_fresh_in_range_reading(self):
        result = evaluate_monitoring_reading(
            SensorReading("sensor-1", "temperature", 25.0, "degC", NOW.isoformat()),
            MonitorPolicy(10, {"temperature": (0.0, 80.0)}),
            now=NOW,
        )
        self.assertEqual(result["status"], "SAFE_TO_CONTINUE")

    def test_monitoring_age_is_rounded_for_stable_evidence_serialization(self):
        result = evaluate_monitoring_reading(
            SensorReading(
                "sensor-1", "temperature", 25.0, "degC",
                (NOW - timedelta(milliseconds=1.4)).isoformat(),
            ),
            MonitorPolicy(10),
            now=NOW,
        )
        self.assertEqual(result["reading_age_seconds"], 0.001)

    def test_state_machine_rejects_skipped_preflight(self):
        machine = ExecutionStateMachine("exp-1")
        with self.assertRaises(ValueError):
            machine.transition("RUNNING", reason="skip checks", actor="operator")

    def test_state_machine_records_and_verifies_guarded_transitions(self):
        machine = ExecutionStateMachine("exp-1")
        machine.transition("PREFLIGHT", reason="start checks", actor="controller")
        machine.transition("READY", reason="preflight passed", actor="reviewer")
        machine.transition("RUNNING", reason="authorized run", actor="operator")
        machine.transition("PAUSED", reason="sensor drift", actor="monitor")
        machine.transition("ABORTED", reason="interlock concern", actor="operator")
        self.assertTrue(machine.verify_ledger()["valid"])
        machine.events[1]["reason"] = "tampered"
        self.assertFalse(machine.verify_ledger()["valid"])

    def test_terminal_states_cannot_resume(self):
        machine = ExecutionStateMachine("exp-1")
        machine.transition("ABORTED", reason="cancelled", actor="operator")
        with self.assertRaises(ValueError):
            machine.transition("RUNNING", reason="resume", actor="operator")


if __name__ == "__main__":
    unittest.main()
