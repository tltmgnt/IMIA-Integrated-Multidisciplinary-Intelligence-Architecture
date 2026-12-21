import copy
import unittest

from imia.experiment import create_experiment_record, replay_experiment


def sample_problem():
    return {
        "problem_id": "experiment-1",
        "title": "Deterministic experiment",
        "variables": {"x": {"min": 0, "max": 5}, "y": {"min": 0, "max": 4}},
        "objective": {"sense": "max", "coefficients": {"x": 3, "y": 2}},
        "constraints": [
            {"name": "capacity", "coefficients": {"x": 1, "y": 1},
             "sense": "<=", "rhs": 5}
        ],
    }


class ExperimentReplayTests(unittest.TestCase):
    def test_record_replays_to_same_deterministic_result(self):
        record = create_experiment_record(
            sample_problem(), environment={"python": "3.11", "platform": "test"}
        )
        result = replay_experiment(record)
        self.assertTrue(result["valid"])
        self.assertTrue(result["reproduced"])
        self.assertEqual(result["original_result_digest"], result["replayed_result_digest"])

    def test_record_digest_detects_metadata_tampering(self):
        record = create_experiment_record(sample_problem())
        altered = copy.deepcopy(record)
        altered["environment"]["python"] = "tampered"
        result = replay_experiment(altered)
        self.assertFalse(result["valid"])
        self.assertIn("experiment record digest mismatch", result["errors"])

    def test_artifact_digest_detects_result_tampering(self):
        record = create_experiment_record(sample_problem())
        altered = copy.deepcopy(record)
        altered["run_artifact"]["candidate"]["objective_value"] = -999
        result = replay_experiment(altered)
        self.assertFalse(result["valid"])
        self.assertIn("experiment record digest mismatch", result["errors"])

    def test_event_chain_detects_event_tampering(self):
        record = create_experiment_record(sample_problem())
        altered = copy.deepcopy(record)
        altered["run_artifact"]["audit"]["events"][0]["payload"]["problem_digest"] = "0" * 64
        result = replay_experiment(altered)
        self.assertFalse(result["valid"])
        self.assertTrue(any("audit event 1 digest mismatch" in e for e in result["errors"]))

    def test_changed_problem_is_not_accepted_as_same_experiment(self):
        record = create_experiment_record(sample_problem())
        altered = copy.deepcopy(record)
        altered["run_artifact"]["problem"]["title"] = "Changed after run"
        result = replay_experiment(altered)
        self.assertFalse(result["valid"])
        self.assertIn("problem digest mismatch", result["errors"])


if __name__ == "__main__":
    unittest.main()
