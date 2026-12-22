import unittest
from copy import deepcopy
from imia.integration_acceptance import run_acceptance, check_audit, example
from imia.workflow import run_problem, WorkflowError


class AcceptanceTests(unittest.TestCase):
    def test_report(self):
        report = run_acceptance()
        self.assertTrue(report["passed"])
        self.assertEqual(len(report["checks"]), 5)

    def test_modified_event(self):
        artifact = run_problem(example())
        artifact["audit"]["events"][0]["event_type"] = "ALTERED"
        self.assertFalse(check_audit(artifact))

    def test_malformed_artifact(self):
        for artifact in ({}, None, [], {"artifact_digest": "bad"}):
            with self.subTest(artifact=artifact):
                self.assertFalse(check_audit(artifact))

    def test_missing_constraint_coefficients_rejected(self):
        p = example()
        del p["constraints"][0]["coefficients"]
        with self.assertRaises(WorkflowError):
            run_problem(p)

    def test_infeasible(self):
        p = example()
        p["constraints"][0]["rhs"] = -1
        artifact = run_problem(p)
        self.assertEqual(artifact["verification"]["status"], "INFEASIBLE")
        self.assertTrue(check_audit(artifact))


if __name__ == "__main__":
    unittest.main()
