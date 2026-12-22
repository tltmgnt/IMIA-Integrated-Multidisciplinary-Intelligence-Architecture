import unittest
from copy import deepcopy
from imia.source_lemma_catalog import candidate_id
from imia.rh_ledger_evidence import SERIES_STATEMENT, build_series_ledger, replay_series_ledger


class SeriesLedgerTests(unittest.TestCase):
    def setUp(self):
        self.pid = "rh"
        self.digest = "a" * 64  # fixture, not a verified source
        self.cid = candidate_id(self.pid, SERIES_STATEMENT)
        self.entries = [{"problem_id": self.pid, "statement": SERIES_STATEMENT,
                         "source_sha256": self.digest, "source_locator": "fixture",
                         "assumptions": ["k >= 2"], "obligations": ["derive bound"]}]
        self.sources = {self.pid: self.digest}
        self.specs = [{"problem_id": self.pid, "source_sha256": self.digest,
                       "status": "DRAFT", "lemmas": [SERIES_STATEMENT]}]
        self.graphs = [{"problem_id": self.pid, "source_sha256": self.digest,
                        "status": "DRAFT", "root": "root", "nodes": [{"id": "root"}]}]
        self.inputs = (self.entries, self.sources, self.specs, self.graphs)

    def test_build_and_replay(self):
        report = build_series_ledger(*self.inputs, self.cid, 2, 5)
        self.assertTrue(report["replay"]["matches"])
        self.assertTrue(replay_series_ledger(report, *self.inputs)["matches"])
        self.assertEqual(report["ledger"]["linked"][0]["review"]["status"], "PROPOSED")
        self.assertEqual(report["proof_validity"], "NOT_ASSESSED")

    def test_unknown_candidate(self):
        with self.assertRaises(ValueError):
            build_series_ledger(*self.inputs, "unknown", 2, 5)

    def test_source_mismatch(self):
        self.entries[0]["source_sha256"] = "b" * 64
        with self.assertRaises(ValueError):
            build_series_ledger(*self.inputs, self.cid, 2, 5)

    def test_wrong_statement(self):
        self.entries[0]["statement"] = "Unrelated claim"
        self.specs[0]["lemmas"] = ["Unrelated claim"]
        cid = candidate_id(self.pid, "Unrelated claim")
        with self.assertRaises(ValueError):
            build_series_ledger(*self.inputs, cid, 2, 5)

    def test_report_tampering(self):
        report = build_series_ledger(*self.inputs, self.cid, 2, 5)
        altered = deepcopy(report)
        altered["source_sha256"] = "b" * 64
        self.assertFalse(replay_series_ledger(altered, *self.inputs)["matches"])
