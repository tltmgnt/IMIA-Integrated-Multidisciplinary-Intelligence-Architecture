import tempfile
import unittest
from pathlib import Path

from imia.execution_envelope import append_execution, create_execution_envelope, verify_ledger
from imia.independent_reproduction import reproduce_execution


def primary_record():
    return create_execution_envelope(
        cycle_id="cycle-1",
        campaign_id="C1",
        run_id="primary-1",
        source_commit="abc123",
        implementation_id="reference.impl.v1",
        code_digest="primary-code-digest",
        started_at="2026-01-01T00:00:00+00:00",
        completed_at="2026-01-01T00:00:01+00:00",
        status="COMPLETED",
        parameters={},
        inputs={"n": 5},
        environment={"python": "3.12", "platform": "runtime-A"},
        output={"value": 25},
    )


class IndependentReproductionTests(unittest.TestCase):
    def test_distinct_implementation_reproduces_matching_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            ledger_path = Path(tmp) / "ledger.jsonl"
            primary = primary_record()
            append_execution(ledger_path, primary)
            result = reproduce_execution(
                primary, lambda inputs: {"value": inputs["n"] ** 2},
                implementation_id="alternate.impl.v2",
                code_digest="alternate-code-digest",
                source_commit="def456",
                environment={"python": "3.12", "platform": "runtime-A"},
                ledger_path=ledger_path,
            )
            self.assertTrue(result["comparison"]["matches_primary"])
            self.assertFalse(result["scientific_independence_established"])
            ledger = verify_ledger(ledger_path)
            self.assertTrue(ledger["valid"])
            self.assertEqual(ledger["record_count"], 2)

    def test_same_implementation_is_rejected_for_implementation_independence(self):
        with tempfile.TemporaryDirectory() as tmp:
            primary = primary_record()
            with self.assertRaisesRegex(ValueError, "distinct implementation_id"):
                reproduce_execution(
                    primary, lambda inputs: {"value": 25},
                    implementation_id=primary["implementation_id"],
                    code_digest="same-code",
                    source_commit="def456",
                    environment={"python": "3.12", "platform": "runtime-A"},
                    ledger_path=Path(tmp) / "ledger.jsonl",
                )

    def test_distinct_environment_is_required_for_environment_independence(self):
        with tempfile.TemporaryDirectory() as tmp:
            primary = primary_record()
            with self.assertRaisesRegex(ValueError, "environment must differ"):
                reproduce_execution(
                    primary, lambda inputs: {"value": 25},
                    implementation_id="reference.impl.v1",
                    code_digest="same-code",
                    source_commit="def456",
                    environment=dict(primary["environment"]),
                    ledger_path=Path(tmp) / "ledger.jsonl",
                    reproduction_kind="INDEPENDENT_ENVIRONMENT",
                )

    def test_failed_reproduction_is_persisted(self):
        with tempfile.TemporaryDirectory() as tmp:
            ledger_path = Path(tmp) / "ledger.jsonl"
            primary = primary_record()
            append_execution(ledger_path, primary)

            def fail(_inputs):
                raise RuntimeError("independent runner failed")

            result = reproduce_execution(
                primary, fail,
                implementation_id="alternate.impl.v2",
                code_digest="alternate-code-digest",
                source_commit="def456",
                environment={"python": "3.12", "platform": "runtime-B"},
                ledger_path=ledger_path,
                reproduction_kind="INDEPENDENT_IMPLEMENTATION",
            )
            self.assertEqual(result["record"]["status"], "FAILED")
            self.assertIsNone(result["comparison"]["matches_primary"])
            self.assertTrue(verify_ledger(ledger_path)["valid"])
            self.assertEqual(verify_ledger(ledger_path)["record_count"], 2)
