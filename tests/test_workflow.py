import json
import tempfile
import unittest
from pathlib import Path

from imia.workflow import WorkflowError, run_problem, save_artifact, validate_problem


def sample():
    return {
        "problem_id": "production-plan-1",
        "title": "Small production planning example",
        "variables": {"widgets": {"min": 0, "max": 5}, "gadgets": {"min": 0, "max": 4}},
        "objective": {"sense": "max", "coefficients": {"widgets": 5, "gadgets": 4}},
        "constraints": [
            {"name": "labor", "coefficients": {"widgets": 2, "gadgets": 1}, "sense": "<=", "rhs": 8},
            {"name": "material", "coefficients": {"widgets": 1, "gadgets": 2}, "sense": "<=", "rhs": 7},
        ],
    }


class WorkflowTests(unittest.TestCase):
    def test_end_to_end_candidate_and_verification(self):
        result = run_problem(sample())
        self.assertEqual(result["candidate"]["status"], "CANDIDATE")
        self.assertEqual(result["candidate"]["assignment"], {"gadgets": 2, "widgets": 3})
        self.assertEqual(result["candidate"]["objective_value"], 23)
        self.assertEqual(result["verification"]["status"], "PASS")
        self.assertEqual(result["disposition"], "VERIFIED_CANDIDATE_REQUIRES_HUMAN_REVIEW")
        self.assertEqual(len(result["audit"]["events"]), 4)

    def test_no_feasible_candidate(self):
        problem = sample()
        problem["constraints"] = [{"name": "impossible", "coefficients": {"widgets": 1},
                                   "sense": ">=", "rhs": 99}]
        result = run_problem(problem)
        self.assertEqual(result["candidate"]["status"], "NO_FEASIBLE_SOLUTION")
        self.assertEqual(result["verification"]["status"], "INFEASIBLE")

    def test_non_integer_bounds_rejected(self):
        problem = sample()
        problem["variables"]["widgets"]["max"] = 5.5
        self.assertTrue(validate_problem(problem))
        with self.assertRaises(WorkflowError):
            run_problem(problem)

    def test_unknown_variable_rejected(self):
        problem = sample()
        problem["objective"]["coefficients"]["unknown"] = 2
        with self.assertRaises(WorkflowError):
            run_problem(problem)

    def test_budget_enforced(self):
        with self.assertRaises(WorkflowError):
            run_problem(sample(), max_states=2)

    def test_atomic_artifact_persistence(self):
        result = run_problem(sample())
        with tempfile.TemporaryDirectory() as directory:
            path = save_artifact(result, Path(directory) / "nested" / "run.json")
            restored = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(restored["artifact_digest"], result["artifact_digest"])
        self.assertEqual(restored["audit"]["head_digest"], result["audit"]["head_digest"])


if __name__ == "__main__":
    unittest.main()
