from __future__ import annotations
import copy
import json
import unittest
from pathlib import Path
from tools.validate_omega_eventuality_candidates import validate

CATALOG = Path(__file__).parents[1] / "research/p-vs-np/eventuality/OMEGA_EVENTUALITY_CANDIDATES.json"


class OmegaEventualityCandidateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = json.loads(CATALOG.read_text(encoding="utf-8"))

    def test_exact_200_candidates_and_20_domains(self):
        self.assertEqual(self.catalog["scenario_count"], 200)
        self.assertEqual(self.catalog["domain_count"], 20)
        self.assertEqual(validate(self.catalog), [])

    def test_all_candidates_are_unclassified_and_unverified(self):
        for row in self.catalog["scenarios"]:
            self.assertEqual(row["canonical_event_id"], "UNCLASSIFIED")
            self.assertEqual(row["classification_status"], "UNCLASSIFIED")
            self.assertEqual(row["execution_status"], "NOT_RUN")
            self.assertEqual(row["implementation_status"], "NOT_IMPLEMENTED")
            self.assertEqual(row["evidence_refs"], [])

    def test_duplicate_candidate_id_is_rejected(self):
        changed = copy.deepcopy(self.catalog)
        changed["scenarios"][1]["id"] = changed["scenarios"][0]["id"]
        self.assertTrue(validate(changed))

    def test_candidate_cannot_claim_canonical_mapping(self):
        changed = copy.deepcopy(self.catalog)
        changed["scenarios"][0]["canonical_event_id"] = "E001"
        self.assertTrue(any("cannot claim canonical classification" in e for e in validate(changed)))

    def test_candidate_cannot_claim_pass(self):
        changed = copy.deepcopy(self.catalog)
        changed["scenarios"][0]["execution_status"] = "PASS"
        self.assertTrue(any("cannot establish canonical coverage PASS" in e for e in validate(changed)))

    def test_domain_index_must_cover_each_candidate_once(self):
        changed = copy.deepcopy(self.catalog)
        changed["domains"][0]["scenario_ids"].pop()
        self.assertTrue(any("exactly 10" in e or "cover every candidate" in e for e in validate(changed)))


if __name__ == "__main__":
    unittest.main()
