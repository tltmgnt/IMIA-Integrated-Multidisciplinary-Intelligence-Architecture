from __future__ import annotations

import copy
import json
import unittest
from pathlib import Path

from tools.validate_eventuality_matrix import validate_matrix


MATRIX_PATH = Path(__file__).parents[1] / "docs" / "UEE_EVENTUALITY_MATRIX_V1.json"


class EventualityMatrixTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.matrix = json.loads(MATRIX_PATH.read_text(encoding="utf-8"))

    def test_catalogue_has_140_unique_scenarios(self):
        self.assertEqual(self.matrix["scenario_count"], 140)
        self.assertEqual(len({item["id"] for item in self.matrix["scenarios"]}), 140)
        self.assertEqual(validate_matrix(self.matrix), [])

    def test_all_scenarios_begin_unverified(self):
        self.assertTrue(all(item["status"] == "SPECIFIED" for item in self.matrix["scenarios"]))
        self.assertTrue(all(item["evidence_refs"] == [] for item in self.matrix["scenarios"]))

    def test_status_cannot_advance_without_evidence(self):
        mutated = copy.deepcopy(self.matrix)
        mutated["scenarios"][0]["status"] = "TESTED"
        self.assertTrue(any("without evidence_refs" in e for e in validate_matrix(mutated)))

    def test_duplicate_ids_are_rejected(self):
        mutated = copy.deepcopy(self.matrix)
        mutated["scenarios"][1]["id"] = mutated["scenarios"][0]["id"]
        self.assertTrue(any("duplicate scenario id" in e for e in validate_matrix(mutated)))

    def test_invalid_disposition_is_rejected(self):
        mutated = copy.deepcopy(self.matrix)
        mutated["scenarios"][0]["expected_disposition"] = "IGNORE"
        self.assertTrue(any("expected_disposition is invalid" in e for e in validate_matrix(mutated)))

    def test_domain_index_must_cover_exact_scenario_set(self):
        mutated = copy.deepcopy(self.matrix)
        mutated["domains"][0]["scenario_ids"].pop()
        self.assertTrue(any("must cover each scenario" in e for e in validate_matrix(mutated)))


if __name__ == "__main__":
    unittest.main()
