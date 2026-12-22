import unittest
from imia.source_lemma_catalog import build_catalog, candidate_id, serialize_catalog


class CatalogTests(unittest.TestCase):
    def setUp(self):
        self.sources = {"example": "a" * 64}
        self.entry = {"problem_id": "example", "statement": "For integers n, n*n >= 0.",
                      "source_sha256": "a" * 64, "source_locator": "example: section 1",
                      "assumptions": ["n is an integer"],
                      "obligations": ["Prove the statement for all integers"]}

    def test_catalog(self):
        result = build_catalog([self.entry], self.sources)
        row = result["candidates"][0]
        self.assertEqual(row["candidate_id"], candidate_id("example", self.entry["statement"]))
        self.assertEqual(row["proof_validity"], "NOT_ASSESSED")
        self.assertEqual(row["source_review"], "NOT_ASSESSED")
        self.assertEqual(serialize_catalog(result), serialize_catalog(build_catalog([self.entry], self.sources)))

    def test_duplicate_and_digest(self):
        with self.assertRaises(ValueError):
            build_catalog([self.entry, self.entry], self.sources)
        with self.assertRaises(ValueError):
            build_catalog([dict(self.entry, source_sha256="b" * 64)], self.sources)

    def test_missing_assumptions(self):
        with self.assertRaises(ValueError):
            build_catalog([dict(self.entry, assumptions=[])], self.sources)

    def test_unknown_problem(self):
        with self.assertRaises(ValueError):
            build_catalog([self.entry], {})
