import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import subprocess

from imia.identity_certificate import construct
from imia.lean_generalization import export
from imia.generalization_execution import execute
from imia.transactional_generalization import transition
from imia.automatic_invalidation import add_dependency


class TransactionalGeneralizationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.db = str(Path(self.temp.name) / "registry.sqlite")
        self.c = construct([1, 2], [1, 2])
        self.a = export(self.c)

    def run_lean(self, code):
        with patch("imia.generalization_execution.subprocess.run") as run:
            run.side_effect = [subprocess.CompletedProcess([], 0, "Lean test", ""),
                               subprocess.CompletedProcess([], code, "", "")]
            return execute(self.c, self.a, self.db)

    def test_review_and_invalidation(self):
        self.assertEqual(transition(self.db, self.c, self.a)["state"], "OPEN")
        with self.assertRaises(ValueError):
            transition(self.db, self.c, self.a, reviewer="reviewer", evidence="missing")
        e = self.run_lean(0)
        result = transition(self.db, self.c, self.a, reviewer="reviewer", evidence=e["sha256"])
        self.assertEqual(result["state"], "DISCHARGED")
        self.run_lean(1)
        self.assertEqual(transition(self.db, self.c, self.a)["state"], "REOPENED")
        with self.assertRaises(ValueError):
            transition(self.db, self.c, self.a, reviewer="reviewer", evidence=e["sha256"])

    def test_dependency_gate(self):
        c2 = construct([3], [3])
        a2 = export(c2)
        parent = transition(self.db, c2, a2)["id"]
        child = transition(self.db, self.c, self.a)["id"]
        add_dependency(self.db, parent, child)
        e = self.run_lean(0)
        with self.assertRaises(ValueError):
            transition(self.db, self.c, self.a, reviewer="reviewer", evidence=e["sha256"])

    def test_tampering(self):
        self.a["payload"]["source"] += "axiom bad : False"
        with self.assertRaises(ValueError):
            transition(self.db, self.c, self.a)


if __name__ == "__main__":
    unittest.main()
