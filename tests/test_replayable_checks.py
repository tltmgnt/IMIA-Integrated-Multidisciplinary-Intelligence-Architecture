import unittest
from imia.lemma_review import Review
from imia.replayable_checks import execute, replay


class ReplayTests(unittest.TestCase):
    def setUp(self):
        self.c = Review("demo", "toy", "Integer squares are nonnegative", "root")
        self.m = {"predicate": "integer-square-nonnegative-v1", "candidate_id": "demo",
                  "values": [-2, -1, 0, 1, 2], "limit": 10}

    def test_replay(self):
        record = execute(self.c, self.m)
        self.assertTrue(replay(self.c, record)["matches"])
        self.assertEqual(record["report"]["finite_check"]["checked"], 5)
        self.assertEqual(record["report"]["proof_validity"], "NOT_ASSESSED")

    def test_mismatch(self):
        record = execute(self.c, self.m)
        other = Review("demo", "toy", "Different statement", "root")
        self.assertFalse(replay(other, record)["matches"])

    def test_invalid(self):
        for changes in [{"predicate": "missing"}, {"candidate_id": "other"},
                        {"limit": 0}, {"values": [True]}, {"extra": 1}]:
            with self.assertRaises(ValueError):
                execute(self.c, dict(self.m, **changes))

    def test_limit(self):
        record = execute(self.c, dict(self.m, limit=1))
        self.assertEqual(record["report"]["finite_check"]["status"], "INCONCLUSIVE_LIMIT")
