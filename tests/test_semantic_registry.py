import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from imia.semantic_review import SemanticReview
from imia.semantic_registry import ReviewRegistry
from imia.statement_correspondence import StatementStructure


class RegistryTests(unittest.TestCase):
    def setUp(self):
        self.s = StatementStructure("P", (), (), ())
        self.r = SemanticReview("O1", self.s, self.s, "reviewer", "Checked", "ACCEPTED")
        self.reg = ReviewRegistry()

    def status(self):
        return self.reg.assess("O1", self.s, self.s)

    def test_missing_and_roundtrip(self):
        self.assertEqual(self.status()["status"], "MISSING")
        self.reg.append(self.r)
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "reviews.json"
            self.reg.save(p)
            loaded = ReviewRegistry.load(p)
        self.assertEqual(loaded.assess("O1", self.s, self.s), self.status())
        self.assertEqual(self.status()["proof_validity"], "NOT_ASSESSED")

    def test_conflict_and_supersession(self):
        first = self.reg.append(self.r)
        second = self.reg.append(replace(self.r, decision="REJECTED"))
        self.assertEqual(self.status()["status"], "CONFLICT")
        self.reg.append(self.r, supersedes=second)
        self.assertTrue(self.status()["semantic_gate_passed"])
        with self.assertRaises(ValueError):
            self.reg.append(self.r, supersedes=first + 1)

    def test_stale_blocks_acceptance(self):
        self.reg.append(self.r)
        changed = replace(self.s, statement="Q")
        self.assertEqual(self.reg.assess("O1", changed, self.s)["status"], "STALE")
        self.reg.append(replace(self.r, original=changed))
        self.assertEqual(self.reg.assess("O1", changed, self.s)["status"], "STALE")

    def test_cross_obligation_supersession_rejected(self):
        i = self.reg.append(self.r)
        with self.assertRaises(ValueError):
            self.reg.append(replace(self.r, obligation_id="O2"), supersedes=i)
