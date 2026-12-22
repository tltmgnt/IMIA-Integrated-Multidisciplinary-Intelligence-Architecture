import unittest
from imia.lemma_candidates import generate_candidates, evaluate_candidate


class TestCandidates(unittest.TestCase):
    def setUp(self):
        self.spec = {"problem_id": "p", "source_sha256": "a" * 64,
                     "status": "DRAFT", "lemmas": ["Example statement"]}
        self.graph = {"problem_id": "p", "source_sha256": "a" * 64,
                      "status": "DRAFT", "root": "n", "nodes": [{"id": "n"}]}

    def test_deterministic(self):
        a = generate_candidates([self.spec], [self.graph])
        self.assertEqual(a, generate_candidates([self.spec], [self.graph]))
        self.assertEqual(a[0].status, "PROPOSED")
        self.assertEqual(evaluate_candidate(a[0])["proof_validity"], "NOT_ASSESSED")

    def test_empty(self):
        self.spec["lemmas"] = []
        self.assertEqual(generate_candidates([self.spec], [self.graph]), [])

    def test_mismatch(self):
        self.spec["source_sha256"] = "b" * 64
        with self.assertRaises(ValueError):
            generate_candidates([self.spec], [self.graph])

    def test_duplicate(self):
        self.spec["lemmas"] *= 2
        with self.assertRaises(ValueError):
            generate_candidates([self.spec], [self.graph])

    def test_unknown_problem(self):
        self.spec["problem_id"] = "other"
        with self.assertRaises(ValueError):
            generate_candidates([self.spec], [self.graph])

    def test_invalid_status(self):
        self.spec["status"] = "PROVED"
        with self.assertRaises(ValueError):
            generate_candidates([self.spec], [self.graph])
