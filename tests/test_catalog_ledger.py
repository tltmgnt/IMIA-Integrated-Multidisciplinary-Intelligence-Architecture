import unittest
from imia.catalog_ledger import link_catalog
from imia.source_lemma_catalog import candidate_id


class CatalogLedgerTests(unittest.TestCase):
    def setUp(self):
        self.digest = "a" * 64
        self.statement = "For integer n, n*n is nonnegative."
        self.entry = {"problem_id": "p", "statement": self.statement,
                      "source_sha256": self.digest, "source_locator": "example section",
                      "assumptions": ["n integer"], "obligations": ["prove for all n"]}
        self.spec = {"problem_id": "p", "source_sha256": self.digest,
                     "status": "DRAFT", "lemmas": [self.statement]}
        self.graph = {"problem_id": "p", "source_sha256": self.digest,
                      "status": "DRAFT", "root": "root", "nodes": [{"id": "root"}]}

    def link(self, entries):
        return link_catalog(entries, {"p": self.digest}, [self.spec], [self.graph])

    def test_link(self):
        result = self.link([self.entry])
        self.assertEqual(result["linked"][0]["review"]["candidate_id"],
                         candidate_id("p", self.statement))
        self.assertEqual(result["linked"][0]["review"]["status"], "PROPOSED")
        self.assertEqual(result["proof_validity"], "NOT_ASSESSED")

    def test_unlinked(self):
        self.assertEqual(len(self.link([])["unlinked_candidate_ids"]), 1)

    def test_missing(self):
        self.spec["lemmas"] = []
        with self.assertRaises(ValueError):
            self.link([self.entry])

    def test_source_mismatch(self):
        self.spec["source_sha256"] = "b" * 64
        self.graph["source_sha256"] = "b" * 64
        with self.assertRaises(ValueError):
            self.link([self.entry])
