import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from imia.identity_certificate import construct
from imia.lean_generalization import export
from imia.generalization_execution import execute, history, acceptance


class ExecutionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.db = str(Path(self.temp.name) / "runs.sqlite")
        self.c = construct([1, -2], [1, -2])
        self.a = export(self.c)

    @patch("imia.generalization_execution.subprocess.run")
    def test_success_then_failure(self, run):
        run.side_effect = [
            subprocess.CompletedProcess([], 0, "Lean test", ""),
            subprocess.CompletedProcess([], 0, "", ""),
            subprocess.CompletedProcess([], 0, "Lean test", ""),
            subprocess.CompletedProcess([], 1, "", "error")]
        self.assertFalse(acceptance(self.db, self.c, self.a)["accepted"])
        execute(self.c, self.a, self.db)
        self.assertTrue(acceptance(self.db, self.c, self.a)["accepted"])
        execute(self.c, self.a, self.db)
        self.assertFalse(acceptance(self.db, self.c, self.a)["accepted"])
        self.assertEqual(len(history(self.db, self.c)), 2)

    @patch("imia.generalization_execution.subprocess.run", side_effect=FileNotFoundError())
    def test_missing_tool(self, run):
        self.assertEqual(execute(self.c, self.a, self.db)["payload"]["status"], "ERROR")
        self.assertFalse(acceptance(self.db, self.c, self.a)["accepted"])

    @patch("imia.generalization_execution.subprocess.run", side_effect=subprocess.TimeoutExpired("lean", 1))
    def test_timeout(self, run):
        self.assertEqual(execute(self.c, self.a, self.db)["payload"]["status"], "TIMEOUT")
        self.assertFalse(acceptance(self.db, self.c, self.a)["accepted"])

    def test_tamper(self):
        self.a["payload"]["source"] += "axiom bad : False"
        with self.assertRaises(ValueError):
            execute(self.c, self.a, self.db)
        with self.assertRaises(ValueError):
            acceptance(self.db, self.c, self.a)


if __name__ == "__main__":
    unittest.main()
