import unittest
from copy import deepcopy
from imia.rh_series_evidence import make_series_evidence, replay_series_evidence


class SeriesEvidenceTests(unittest.TestCase):
    def test_replay(self):
        record = make_series_evidence("candidate-1", 2, 5)
        result = replay_series_evidence(record, "candidate-1")
        self.assertTrue(result["matches"])
        self.assertEqual(result["proof_validity"], "NOT_ASSESSED")

    def test_wrong_candidate(self):
        record = make_series_evidence("candidate-1", 2, 5)
        with self.assertRaises(ValueError):
            replay_series_evidence(record, "candidate-2")

    def test_tampering(self):
        record = make_series_evidence("candidate-1", 2, 5)
        changed = deepcopy(record)
        changed["payload"]["result"]["lower"] = "0"
        with self.assertRaises(ValueError):
            replay_series_evidence(changed, "candidate-1")

    def test_invalid_inputs(self):
        for args in [("", 2, 1), ("x", 1, 1), ("x", 2, 0), ("x", True, 1)]:
            with self.assertRaises(ValueError):
                make_series_evidence(*args)
