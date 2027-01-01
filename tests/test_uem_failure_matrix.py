"""Tests for the UEM-Ω failure-eventuality matrix."""
from __future__ import annotations
import copy
import json
import unittest
from pathlib import Path
from tools.validate_uem_failure_matrix import validate

ROOT = Path(__file__).resolve().parents[1]

class FailureMatrixTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.matrix = json.loads((ROOT / "docs/assurance/UEM_FAILURE_EVENTUALITY_MATRIX_V1.json").read_text(encoding="utf-8"))

    def test_repository_matrix_validates(self):
        self.assertEqual(validate(self.matrix), [])

    def test_duplicate_failure_id_rejected(self):
        value = copy.deepcopy(self.matrix)
        value["failure_classes"][1]["id"] = "F01"
        self.assertTrue(any("unique failure IDs" in e for e in validate(value)))

    def test_coverage_promotion_rejected(self):
        value = copy.deepcopy(self.matrix)
        value["status"] = "COVERAGE_VERIFIED"
        self.assertTrue(any("status must not claim" in e for e in validate(value)))

    def test_noncanonical_examples_required(self):
        value = copy.deepcopy(self.matrix)
        value["failure_classes"][0]["examples_are_noncanonical"] = False
        self.assertTrue(any("noncanonical" in e for e in validate(value)))

    def test_search_status_vocabulary_is_closed(self):
        value = copy.deepcopy(self.matrix)
        value["search_statuses"].append("DONE")
        self.assertTrue(any("search_statuses" in e for e in validate(value)))

    def test_event_id_allocation_boundary_is_enforced(self):
        value = copy.deepcopy(self.matrix)
        value["compatibility"]["taxonomy_classes_do_not_allocate_event_ids"] = False
        self.assertTrue(any("taxonomy_classes_do_not_allocate_event_ids" in e for e in validate(value)))

    def test_malformed_nested_records_do_not_raise(self):
        value = copy.deepcopy(self.matrix)
        value["failure_classes"][0] = None
        value["governance"] = []
        errors = validate(value)
        self.assertTrue(any("failure_classes[0]" in e for e in errors))
        self.assertTrue(any("governance must be an object" in e for e in errors))

    def test_non_object_input_returns_error(self):
        self.assertEqual(validate([]), ["matrix must be an object"])

if __name__ == "__main__":
    unittest.main()
