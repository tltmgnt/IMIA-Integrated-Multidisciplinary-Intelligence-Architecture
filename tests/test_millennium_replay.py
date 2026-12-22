import unittest
from dataclasses import asdict
from imia.lemma_review import Review
from imia.millennium_replay import build_replay


class MillenniumReplayTests(unittest.TestCase):
    def setUp(self):
        self.rows = [asdict(Review("demo", "toy", "Integer squares are nonnegative", "root"))]
        self.manifest = {"candidate_id": "demo", "predicate": "integer-square-nonnegative-v1",
                         "values": [-2, 0, 2], "limit": 10}

    def test_empty_is_not_proof(self):
        r = build_replay(self.rows, [])
        self.assertEqual(r["unchecked_candidate_ids"], ["demo"])
        self.assertEqual(r["check_count"], 0)
        self.assertEqual(r["proof_validity"], "NOT_ASSESSED")

    def test_replay(self):
        r = build_replay(self.rows, [self.manifest])
        self.assertTrue(r["results"][0]["replay"]["matches"])
        self.assertEqual(r["check_count"], 1)
        self.assertEqual(r["unchecked_candidate_ids"], [])

    def test_unknown_and_duplicate(self):
        for manifests in [[dict(self.manifest, candidate_id="missing")],
                          [self.manifest, self.manifest]]:
            with self.assertRaises(ValueError):
                build_replay(self.rows, manifests)
        with self.assertRaises(ValueError):
            build_replay(self.rows * 2, [])
