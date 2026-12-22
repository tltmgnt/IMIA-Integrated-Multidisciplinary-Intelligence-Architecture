import unittest
from copy import deepcopy
from imia.workflow import run_problem
from imia.integration_acceptance import example, digest
from imia.isvee import reproduce, assess_validation
from imia.temporal_registry import TemporalRegistry


class ISVEETests(unittest.TestCase):
    def test_optimum_and_budget(self):
        a = run_problem(example())
        self.assertEqual(reproduce(a)["status"], "LOCAL_REPRODUCTION_PASS")
        self.assertEqual(reproduce(a, 1)["status"], "BLOCKED")

    def test_tampering(self):
        a = run_problem(example())
        a["candidate"]["objective_value"] = 99
        self.assertEqual(reproduce(a)["status"], "BLOCKED")
        a.pop("artifact_digest")
        a["artifact_digest"] = digest(a)
        self.assertEqual(reproduce(a)["status"], "BLOCKED")

    def test_rehashed_wrong_candidate(self):
        a = run_problem(example())
        a["candidate"]["assignment"] = {"x": 1}
        a["candidate"]["objective_value"] = 2
        a.pop("artifact_digest")
        a["artifact_digest"] = digest(a)
        self.assertEqual(reproduce(a)["status"], "BLOCKED")

    def test_infeasible(self):
        p = example()
        p["constraints"][0]["rhs"] = -1
        self.assertEqual(reproduce(run_problem(p))["status"], "LOCAL_INFEASIBILITY_CONFIRMED")

    def test_registry_review(self):
        reg = TemporalRegistry(":memory:")
        try:
            a = run_problem(example())
            reg.put("a", a, {})
            self.assertEqual(assess_validation(reg, "a")["status"], "BLOCKED")
            reg.review("a", True)
            report = assess_validation(reg, "a")
            self.assertEqual(report["status"], "LOCAL_REPRODUCTION_PASS")
            self.assertFalse(report["scientific_validation"])
            reg.review("a", False)
            self.assertEqual(assess_validation(reg, "a")["status"], "BLOCKED")
        finally:
            reg.close()


if __name__ == "__main__":
    unittest.main()
