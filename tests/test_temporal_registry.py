import tempfile
import unittest
from pathlib import Path
from imia.temporal_registry import TemporalRegistry
from imia.integration_acceptance import example, digest
from imia.workflow import run_problem


class TemporalRegistryTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = str(Path(self.tmp.name) / "registry.sqlite")
        self.reg = TemporalRegistry(self.path)
        self.a = run_problem(example())

    def tearDown(self):
        self.reg.close()
        self.tmp.cleanup()

    def chain(self):
        self.reg.put("a", self.a, {})
        self.reg.review("a", True)
        self.reg.put("b", self.a, {"a": digest(self.a)})
        self.reg.review("b", True)
        self.reg.put("c", self.a, {"b": digest(self.a)})
        self.reg.review("c", True)

    def test_persistence(self):
        self.chain()
        self.reg.close()
        self.reg = TemporalRegistry(self.path)
        self.assertEqual(self.reg.evaluate("c")["status"], "ELIGIBLE_FOR_HUMAN_REVIEW")
        self.assertEqual(len(self.reg.events()), 6)

    def test_transitive_invalidation(self):
        self.chain()
        p = example()
        p["title"] = "Updated upstream"
        result = self.reg.put("a", run_problem(p), {})
        self.assertEqual(result["invalidated"], ["b", "c"])
        self.assertEqual(self.reg.evaluate("c")["status"], "BLOCKED")
        with self.assertRaises(ValueError):
            self.reg.review("c", True)
        self.assertEqual(self.reg.snapshot()["a"]["version"], 2)
        self.assertTrue(any(e["kind"] == "INVALIDATED" for e in self.reg.events()))

    def test_repair_requires_new_versions(self):
        self.chain()
        p = example()
        p["title"] = "Updated upstream"
        updated = run_problem(p)
        self.reg.put("a", updated, {})
        self.reg.review("a", True)
        self.reg.put("b", self.a, {"a": digest(updated)})
        self.reg.review("b", True)
        self.assertEqual(self.reg.evaluate("c")["status"], "BLOCKED")
        self.reg.put("c", self.a, {"b": digest(self.a)})
        self.reg.review("c", True)
        self.assertEqual(self.reg.evaluate("c")["status"], "ELIGIBLE_FOR_HUMAN_REVIEW")

    def test_review_revocation(self):
        self.chain()
        self.reg.review("a", False)
        self.assertEqual(self.reg.evaluate("c")["status"], "BLOCKED")
        self.assertTrue(self.reg.snapshot()["b"]["stale"])

    def test_cycle_and_bad_pin_rollback(self):
        self.chain()
        before = self.reg.events()
        with self.assertRaises(ValueError):
            self.reg.put("a", self.a, {"c": digest(self.a)})
        with self.assertRaises(ValueError):
            self.reg.put("d", self.a, {"a": "bad"})
        self.assertEqual(self.reg.events(), before)
        self.assertEqual(self.reg.evaluate("c")["status"], "ELIGIBLE_FOR_HUMAN_REVIEW")

    def test_pending_and_unknown(self):
        self.reg.put("a", self.a, {})
        self.assertEqual(self.reg.evaluate("a")["status"], "BLOCKED")
        self.assertEqual(self.reg.evaluate("missing")["status"], "BLOCKED")
        with self.assertRaises(ValueError):
            self.reg.put("b", self.a, {"missing": "bad"})


if __name__ == "__main__":
    unittest.main()
