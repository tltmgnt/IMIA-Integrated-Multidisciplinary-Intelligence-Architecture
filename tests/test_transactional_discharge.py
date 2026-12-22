import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from imia.discovery_workflow import run
from imia.identity_certificate import from_discovery
from imia.lean_identity import export
from imia.lean_discharge import execute
from imia.transactional_discharge import transition, history


class LifecycleTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.db = str(Path(self.tmp.name) / "runs.sqlite")
        self.report = run([1, 2, 1])
        self.cert = from_discovery(self.report, [1, 2, 1])["certificate"]
        self.artifact = export(self.cert)

    def step(self, **kw):
        return transition(self.db, self.report, self.cert, self.artifact, **kw)

    @patch("imia.lean_discharge.subprocess.run")
    def test_discharge_and_reopen(self, run):
        run.return_value = subprocess.CompletedProcess([], 0, "Lean test", "")
        self.assertEqual(self.step()["state"], "OPEN")
        with self.assertRaises(ValueError):
            self.step(reviewer="reviewer", evidence="missing")
        e = execute(self.cert, self.artifact, self.db)
        with self.assertRaises(ValueError):
            self.step(reviewer="reviewer", evidence="wrong")
        result = self.step(reviewer="reviewer", evidence=e["sha256"])
        self.assertEqual(result["state"], "DISCHARGED")
        run.return_value = subprocess.CompletedProcess([], 1, "", "failure")
        execute(self.cert, self.artifact, self.db)
        self.assertEqual(self.step()["state"], "REOPENED")
        with self.assertRaises(ValueError):
            self.step(reviewer="reviewer", evidence=e["sha256"])
        states = [x.get("state") for x in history(self.db, result["id"])]
        self.assertEqual(states, ["OPEN", "DISCHARGED", None, "REOPENED"])

    def test_altered_artifact_rejected(self):
        self.artifact["payload"]["source"] = "altered"
        with self.assertRaises(ValueError):
            self.step()

    @patch("imia.lean_discharge.subprocess.run")
    def test_new_success_requires_new_review(self, run):
        run.return_value = subprocess.CompletedProcess([], 0, "first", "")
        first = execute(self.cert, self.artifact, self.db)
        self.step(reviewer="reviewer", evidence=first["sha256"])
        run.return_value = subprocess.CompletedProcess([], 0, "second", "")
        execute(self.cert, self.artifact, self.db)
        self.assertEqual(self.step()["state"], "REOPENED")
