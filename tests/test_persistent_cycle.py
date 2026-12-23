import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from imia.execution_envelope import verify_ledger
from imia.persistent_cycle import run_persistent_cycle


class PersistentCycleTests(unittest.TestCase):
    def test_six_campaigns_and_same_runtime_replays_are_persisted(self):
        with tempfile.TemporaryDirectory() as tmp:
            report = run_persistent_cycle(tmp, source_commit="test-commit")
            root = Path(tmp) / report["run_id"]
            ledger = verify_ledger(root / "execution-ledger.jsonl")
            self.assertTrue(ledger["valid"])
            self.assertEqual(ledger["record_count"], 12)
            self.assertEqual(len(report["campaigns"]), 6)
            self.assertEqual(report["execution_ledger"]["record_count"], 12)
            records = [entry["record"] for entry in ledger["records"]]
            self.assertEqual(
                sum(record["replay"]["kind"] == "SAME_RUNTIME" for record in records),
                6,
            )
            self.assertTrue(all(record["status"] == "COMPLETED" for record in records))
            self.assertTrue(all(
                record["output"]["matches_primary"]
                for record in records
                if record["replay"]["kind"] == "SAME_RUNTIME"
            ))

    def test_cycle_failure_is_recorded_before_exception_propagates(self):
        with tempfile.TemporaryDirectory() as tmp:
            with patch("imia.persistent_cycle.six_campaign_cycle.run_cycle",
                       side_effect=RuntimeError("synthetic runner failure")):
                with self.assertRaisesRegex(RuntimeError, "synthetic runner failure"):
                    run_persistent_cycle(tmp, source_commit="test-commit")
            ledger = verify_ledger(Path(tmp) / "execution-ledger.jsonl")
            self.assertTrue(ledger["valid"])
            self.assertEqual(ledger["record_count"], 1)
            record = ledger["records"][0]["record"]
            self.assertEqual(record["status"], "FAILED")
            self.assertEqual(record["campaign_id"], "six-campaign-cycle")
