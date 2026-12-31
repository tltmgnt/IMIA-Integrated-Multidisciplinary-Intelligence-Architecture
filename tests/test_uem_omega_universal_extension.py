"""Tests for the UEM-Ω universal taxonomy extension validator."""
from __future__ import annotations

import json
import unittest
from pathlib import Path

from tools.validate_uem_omega_universal_extension import validate

ROOT = Path(__file__).resolve().parents[1]


class UniversalExtensionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.extension = json.loads((ROOT / "research/p-vs-np/eventuality/UEM_OMEGA_UNIVERSAL_EXTENSION_V1.json").read_text())
        cls.catalog = json.loads((ROOT / "research/p-vs-np/eventuality/EVENTUALITY_CATALOG.json").read_text())
        cls.matrix = json.loads((ROOT / "docs/UEE_EVENTUALITY_MATRIX_V1.json").read_text())

    def test_repository_baseline_and_extension_validate(self):
        self.assertEqual(validate(self.extension, self.catalog, self.matrix), [])

    def test_duplicate_domain_id_is_rejected(self):
        extension = json.loads(json.dumps(self.extension))
        extension["domains"][1]["domain_id"] = extension["domains"][0]["domain_id"]
        self.assertTrue(any("unique domain IDs" in e for e in validate(extension, self.catalog, self.matrix)))

    def test_extension_cannot_claim_coverage(self):
        extension = json.loads(json.dumps(self.extension))
        extension["domains"][0]["coverage_status"] = "IMPLEMENTED"
        self.assertTrue(any("coverage_status" in e for e in validate(extension, self.catalog, self.matrix)))

    def test_existing_catalog_ids_are_preserved(self):
        catalog = json.loads(json.dumps(self.catalog))
        catalog["events"][0]["event_id"] = "E999"
        self.assertTrue(any("E001-E160" in e for e in validate(self.extension, catalog, self.matrix)))

    def test_unknown_scenario_id_is_not_silently_added(self):
        matrix = json.loads(json.dumps(self.matrix))
        matrix["scenarios"].append(dict(matrix["scenarios"][0], id="Z999"))
        self.assertTrue(any("140 unique scenario IDs" in e for e in validate(self.extension, self.catalog, matrix)))


if __name__ == "__main__":
    unittest.main()
