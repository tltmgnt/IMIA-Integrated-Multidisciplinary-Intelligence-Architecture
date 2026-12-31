"""Tests for the UEM-Ω universal taxonomy extension validator."""
from __future__ import annotations

import copy
import json
import unittest
from pathlib import Path

from tools.validate_uem_omega_universal_extension import validate

ROOT = Path(__file__).resolve().parents[1]


class UniversalExtensionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.extension = json.loads(
            (ROOT / "research/p-vs-np/eventuality/UEM_OMEGA_UNIVERSAL_EXTENSION_V1.json").read_text()
        )
        cls.catalog = json.loads(
            (ROOT / "research/p-vs-np/eventuality/EVENTUALITY_CATALOG.json").read_text()
        )
        cls.matrix = json.loads((ROOT / "docs/UEE_EVENTUALITY_MATRIX_V1.json").read_text())

    def test_repository_baseline_and_extension_validate(self):
        self.assertEqual(validate(self.extension, self.catalog, self.matrix), [])

    def test_duplicate_domain_id_is_rejected(self):
        extension = copy.deepcopy(self.extension)
        extension["domains"][1]["domain_id"] = extension["domains"][0]["domain_id"]
        self.assertTrue(any("unique domain IDs" in e for e in validate(extension, self.catalog, self.matrix)))

    def test_extension_cannot_claim_coverage(self):
        extension = copy.deepcopy(self.extension)
        extension["domains"][0]["coverage_status"] = "IMPLEMENTED"
        self.assertTrue(any("coverage_status" in e for e in validate(extension, self.catalog, self.matrix)))

    def test_existing_catalog_ids_are_preserved(self):
        catalog = copy.deepcopy(self.catalog)
        catalog["events"][0]["event_id"] = "E999"
        self.assertTrue(any("E001-E160" in e for e in validate(self.extension, catalog, self.matrix)))

    def test_unknown_scenario_id_is_not_silently_added(self):
        matrix = copy.deepcopy(self.matrix)
        matrix["scenarios"].append(dict(matrix["scenarios"][0], id="Z999"))
        self.assertTrue(any("140 unique scenario IDs" in e for e in validate(self.extension, self.catalog, matrix)))

    def test_malformed_catalog_and_matrix_return_errors_not_exceptions(self):
        errors = validate(self.extension, [], None)
        self.assertTrue(any("canonical catalog must be an object" in e for e in errors))
        self.assertTrue(any("operational matrix must be an object" in e for e in errors))

    def test_malformed_nested_contracts_return_errors_not_exceptions(self):
        extension = copy.deepcopy(self.extension)
        extension["compatibility"] = []
        extension["governance"] = None
        errors = validate(extension, self.catalog, self.matrix)
        self.assertTrue(any("compatibility must be an object" in e for e in errors))
        self.assertTrue(any("governance must be an object" in e for e in errors))

    def test_domain_inventory_rejects_non_object_entries(self):
        extension = copy.deepcopy(self.extension)
        extension["domains"][0] = None
        self.assertTrue(any("domains[0] must be an object" in e for e in validate(extension, self.catalog, self.matrix)))

    def test_dimensions_are_exact_and_unique(self):
        extension = copy.deepcopy(self.extension)
        extension["tga_dimensions"].append("structural")
        self.assertTrue(any("tga_dimensions" in e for e in validate(extension, self.catalog, self.matrix)))

    def test_unknown_event_policy_must_be_nonempty_text(self):
        extension = copy.deepcopy(self.extension)
        extension["governance"]["unknown_event_policy"] = " "
        self.assertTrue(any("unknown_event_policy" in e for e in validate(extension, self.catalog, self.matrix)))

    def test_unhashable_domain_and_event_ids_are_rejected_safely(self):
        extension = copy.deepcopy(self.extension)
        catalog = copy.deepcopy(self.catalog)
        extension["domains"][0]["domain_id"] = {"unexpected": "object"}
        catalog["events"][0]["event_id"] = ["E001"]
        errors = validate(extension, catalog, self.matrix)
        self.assertTrue(any("unique domain IDs" in e for e in errors))
        self.assertTrue(any("E001-E160" in e for e in errors))


if __name__ == "__main__":
    unittest.main()
