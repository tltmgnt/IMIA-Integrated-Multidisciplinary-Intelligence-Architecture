import unittest
from copy import deepcopy
from imia.lemma_review import Review
from imia.rh_ledger_evidence import SERIES_STATEMENT
from imia.unified_evidence_registry import execute, replay, SERIES_CHECK


class UnifiedRegistryTests(unittest.TestCase):
    def setUp(self):
        self.candidate = Review("c1", "rh", SERIES_STATEMENT, "root")
        self.manifest = {"check": SERIES_CHECK, "candidate_id": "c1", "k": 2, "n": 5}

    def test_series_replay(self):
        record = execute(self.candidate, self.manifest)
        self.assertTrue(replay(self.candidate, record)["matches"])
        self.assertEqual(record["review_status"], "PROPOSED")
        self.assertEqual(record["proof_validity"], "NOT_ASSESSED")

    def test_finite_dispatch(self):
        manifest = {"check": "finite-predicate-v1", "candidate_id": "c1",
                    "predicate": "integer-square-nonnegative-v1", "values": [-1, 0, 1], "limit": 10}
        record = execute(self.candidate, manifest)
        self.assertTrue(replay(self.candidate, record)["matches"])

    def test_identity_and_statement(self):
        other = Review("c2", "rh", SERIES_STATEMENT, "root")
        with self.assertRaises(ValueError):
            execute(other, self.manifest)
        unrelated = Review("c1", "rh", "unrelated", "root")
        with self.assertRaises(ValueError):
            execute(unrelated, self.manifest)

    def test_unknown_and_extra_fields(self):
        for change in ({"check": "unknown"}, {"extra": 1}):
            with self.assertRaises(ValueError):
                execute(self.candidate, dict(self.manifest, **change))

    def test_tampering(self):
        record = execute(self.candidate, self.manifest)
        altered = deepcopy(record)
        altered["evidence"]["payload"]["result"]["lower"] = "0"
        self.assertFalse(replay(self.candidate, altered)["matches"])

    def test_status_change(self):
        record = execute(self.candidate, self.manifest)
        changed = Review("c1", "rh", SERIES_STATEMENT, "root", status="UNDER_REVIEW")
        self.assertFalse(replay(changed, record)["matches"])
