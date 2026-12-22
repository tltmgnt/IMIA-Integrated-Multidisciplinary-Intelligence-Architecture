import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from imia.identity_certificate import construct
from imia.lean_identity import export
from imia.lean_discharge import execute, history


class DischargeTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.db = str(Path(self.tmp.name) / "runs.sqlite")
        self.cert = construct([1, -2], [1, -2])
        self.artifact = export(self.cert)

    @patch("imia.lean_discharge.subprocess.run")
    def test_success_and_failure(self, run):
        run.side_effect = [
            subprocess.CompletedProcess([], 0, "Lean test", ""),
            subprocess.CompletedProcess([], 0, "", ""),
            subprocess.CompletedProcess([], 0, "Lean test", ""),
            subprocess.CompletedProcess([], 1, "", "error")]
        a = execute(self.cert, self.artifact, self.db)
        b = execute(self.cert, self.artifact, self.db)
        self.assertEqual(a["payload"]["status"], "CHECKED")
        self.assertEqual(b["payload"]["status"], "FAILED")
        self.assertEqual(history(self.db, self.cert), [a, b])
        self.assertFalse(a["payload"]["millennium_solution"])

    @patch("imia.lean_discharge.subprocess.run", side_effect=FileNotFoundError("lean"))
    def test_missing(self, run):
        result = execute(self.cert, self.artifact, self.db)
        self.assertEqual(result["payload"]["status"], "ERROR")

    @patch("imia.lean_discharge.subprocess.run", side_effect=subprocess.TimeoutExpired("lean", 1))
    def test_timeout(self, run):
        result = execute(self.cert, self.artifact, self.db)
        self.assertEqual(result["payload"]["status"], "TIMEOUT")

    def test_tamper(self):
        self.artifact["payload"]["source"] = "axiom bad : False"
        with self.assertRaises(ValueError):
            execute(self.cert, self.artifact, self.db)


if __name__ == "__main__":
    unittest.main()
