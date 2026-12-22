import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from imia.discovery_workflow import run
from imia.identity_certificate import from_discovery
from imia.lean_identity import export
from imia.lean_discharge import execute
from imia.transactional_discharge import transition
from imia.automatic_invalidation import add_dependency


class InvalidationTests(unittest.TestCase):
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
    def test_recording_failure_reopens_immediately(self, run):
        run.return_value = subprocess.CompletedProcess([], 0, "ok", "")
        e = execute(self.cert, self.artifact, self.db)
        self.step(reviewer="reviewer", evidence=e["sha256"])
        run.return_value = subprocess.CompletedProcess([], 1, "", "failed")
        execute(self.cert, self.artifact, self.db)
        import sqlite3
        with sqlite3.connect(self.db) as db:
            self.assertEqual(db.execute("SELECT state FROM formal_obligations").fetchone()[0], "REOPENED")

    def test_cycle_rejected(self):
        key = self.step()["id"]
        with self.assertRaises(ValueError):
            add_dependency(self.db, key, key)

    @patch("imia.lean_discharge.subprocess.run")
    def test_open_parent_blocks_discharge(self, run):
        parent = self.step()["id"]
        other = __import__("imia.discovery_workflow", fromlist=["run"]).run([1, 1])
        cert = from_discovery(other, [1, 1])["certificate"]
        artifact = export(cert)
        child = transition(self.db, other, cert, artifact)["id"]
        add_dependency(self.db, parent, child)
        run.return_value = subprocess.CompletedProcess([], 0, "ok", "")
        e = execute(cert, artifact, self.db)
        with self.assertRaises(ValueError):
            transition(self.db, other, cert, artifact, reviewer="reviewer", evidence=e["sha256"])
        with self.assertRaises(ValueError):
            add_dependency(self.db, child, parent)
