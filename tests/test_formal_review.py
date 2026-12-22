import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from imia.discovery_workflow import run
from imia.identity_certificate import from_discovery
from imia.lean_identity import export
from imia.lean_discharge import execute
from imia.formal_review import assess, record_review


class FormalReviewTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.db = str(Path(self.tmp.name) / "runs.sqlite")
        self.report = run([1, 2, 1])
        self.cert = from_discovery(self.report, [1, 2, 1])["certificate"]
        self.artifact = export(self.cert)

    def test_pending_cannot_accept(self):
        self.assertEqual(assess(self.report, self.cert, self.artifact, self.db)["status"], "PENDING")
        with self.assertRaises(ValueError):
            record_review(None, self.report, self.cert, self.artifact, self.db,
                          {"decision": "ACCEPTED", "evidence": []})

    @patch("imia.lean_discharge.subprocess.run")
    def test_matching_execution_required(self, run):
        import subprocess
        run.return_value = subprocess.CompletedProcess([], 0, "Lean test", "")
        evidence = execute(self.cert, self.artifact, self.db)
        self.assertEqual(assess(self.report, self.cert, self.artifact, self.db)["status"], "CHECKED_LOCAL")
        with self.assertRaises(ValueError):
            record_review(None, self.report, self.cert, self.artifact, self.db,
                          {"decision": "ACCEPTED", "evidence": []})
        with patch("imia.discovery_review.record", return_value="recorded") as record:
            result = record_review(None, self.report, self.cert, self.artifact, self.db,
                                   {"decision": "ACCEPTED", "evidence": [evidence["sha256"]]})
            self.assertEqual(result, "recorded")
            record.assert_called_once()

    @patch("imia.lean_discharge.subprocess.run")
    def test_latest_failure_blocks(self, run):
        import subprocess
        run.return_value = subprocess.CompletedProcess([], 1, "", "failure")
        execute(self.cert, self.artifact, self.db)
        self.assertEqual(assess(self.report, self.cert, self.artifact, self.db)["status"], "UNRESOLVED")
        with self.assertRaises(ValueError):
            record_review(None, self.report, self.cert, self.artifact, self.db,
                          {"decision": "ACCEPTED", "evidence": []})

    def test_mismatched_artifact(self):
        self.artifact["payload"]["source"] = "altered"
        with self.assertRaises(ValueError):
            assess(self.report, self.cert, self.artifact, self.db)


if __name__ == "__main__":
    unittest.main()
