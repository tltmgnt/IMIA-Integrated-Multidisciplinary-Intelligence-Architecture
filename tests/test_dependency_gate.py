import unittest
from copy import deepcopy
from imia.dependency_gate import assess, run_and_assess
from imia.integration_acceptance import example, digest
from imia.workflow import run_problem


class DependencyGateTests(unittest.TestCase):
    def setUp(self):
        self.a = run_problem(example())
        self.nodes = {
            "a": {"artifact": self.a, "dependencies": {}, "review": "approved"},
            "b": {"artifact": self.a, "dependencies": {"a": digest(self.a)}, "review": "approved"},
            "c": {"artifact": self.a, "dependencies": {"b": digest(self.a)}, "review": "approved"},
        }

    def test_valid_chain(self):
        self.assertEqual(assess(self.nodes, "c")["status"], "ELIGIBLE_FOR_HUMAN_REVIEW")

    def test_stale_transitive(self):
        p = example()
        p["title"] = "Revised fixture"
        self.nodes["a"]["artifact"] = run_problem(p)
        result = assess(self.nodes, "c")
        self.assertEqual(result["status"], "BLOCKED")
        self.assertIn("stale dependency: b -> a", result["errors"])

    def test_missing_and_cycle(self):
        self.nodes["a"]["dependencies"] = {"c": digest(self.a), "missing": "x"}
        errors = assess(self.nodes, "c")["errors"]
        self.assertIn("cycle: c", errors)
        self.assertIn("missing node: missing", errors)

    def test_tamper_and_review(self):
        self.nodes["a"]["artifact"] = deepcopy(self.a)
        self.nodes["a"]["artifact"]["candidate"]["objective_value"] = 999
        self.nodes["b"]["review"] = "pending"
        self.assertEqual(assess(self.nodes, "c")["status"], "BLOCKED")

    def test_new_run_requires_review(self):
        updated, result = run_and_assess(example(), {}, "new", {})
        self.assertEqual(updated["new"]["review"], "pending")
        self.assertEqual(result["status"], "BLOCKED")


if __name__ == "__main__":
    unittest.main()
