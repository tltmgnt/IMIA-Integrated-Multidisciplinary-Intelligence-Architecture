import tempfile
import unittest
from pathlib import Path
from imia.finite_evidence import make_evidence, verify_evidence, write_evidence, read_evidence


class FiniteEvidenceTests(unittest.TestCase):
    def setUp(self):
        self.report = {"candidate_id": "lemma-1", "finite_check": {
            "status": "COUNTEREXAMPLE", "counterexample": [0]}}

    def test_round_trip_and_determinism(self):
        with tempfile.TemporaryDirectory() as d:
            path = write_evidence(d, self.report)
            self.assertEqual(path, write_evidence(d, self.report))
            self.assertEqual(read_evidence(path), make_evidence(self.report))

    def test_tampering(self):
        record = make_evidence(self.report)
        record["report"]["candidate_id"] = "changed"
        with self.assertRaises(ValueError):
            verify_evidence(record)

    def test_filename_mismatch(self):
        with tempfile.TemporaryDirectory() as d:
            path = write_evidence(d, self.report)
            other = Path(d) / "wrong.json"
            path.rename(other)
            with self.assertRaises(ValueError):
                read_evidence(other)

    def test_missing_fields(self):
        with self.assertRaises(ValueError):
            make_evidence({"candidate_id": "x"})
        with self.assertRaises(ValueError):
            verify_evidence({"schema": "unknown"})
