from __future__ import annotations

import copy
import json
import unittest
from pathlib import Path

from tools.validate_uem_100_domain_taxonomy import validate_taxonomy


ROOT = Path(__file__).resolve().parents[1]
TAXONOMY_PATH = ROOT / "docs/assurance/UEM_100_DOMAIN_TAXONOMY.json"


class UEM100DomainTaxonomyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.taxonomy = json.loads(TAXONOMY_PATH.read_text(encoding="utf-8"))

    def test_has_exactly_100_ordered_unique_domains_in_ten_families(self):
        self.assertEqual(len(self.taxonomy["domains"]), 100)
        self.assertEqual(
            [row["id"] for row in self.taxonomy["domains"]],
            [f"UEM-D{i:03d}" for i in range(1, 101)],
        )
        self.assertEqual(validate_taxonomy(self.taxonomy), [])

    def test_overlay_does_not_claim_authoritative_mapping_or_coverage(self):
        for row in self.taxonomy["domains"]:
            self.assertEqual(row["scenario_mapping_status"], "UNMAPPED")
            self.assertEqual(row["operational_scenario_refs"], [])
            self.assertEqual(row["canonical_event_refs"], [])
            self.assertEqual(row["coverage_status"], "NOT_ASSESSED")

    def test_duplicate_ids_are_rejected(self):
        value = copy.deepcopy(self.taxonomy)
        value["domains"][1]["id"] = value["domains"][0]["id"]
        self.assertTrue(any("must be UEM-D002" in e or "unique" in e for e in validate_taxonomy(value)))

    def test_mapping_cannot_be_inferred(self):
        value = copy.deepcopy(self.taxonomy)
        value["domains"][0]["canonical_event_refs"] = ["E001"]
        self.assertTrue(any("cannot infer canonical event references" in e for e in validate_taxonomy(value)))

    def test_coverage_cannot_be_promoted_without_evidence(self):
        value = copy.deepcopy(self.taxonomy)
        value["domains"][0]["coverage_status"] = "PASS"
        self.assertTrue(any("cannot claim coverage" in e for e in validate_taxonomy(value)))

    def test_wrong_family_distribution_is_rejected(self):
        value = copy.deepcopy(self.taxonomy)
        value["domains"][0]["family"] = value["domains"][10]["family"]
        self.assertTrue(any("exactly ten domains" in e for e in validate_taxonomy(value)))

    def test_malformed_nested_values_return_errors(self):
        value = copy.deepcopy(self.taxonomy)
        value["domains"][0] = None
        self.assertTrue(validate_taxonomy(value))

    def test_malformed_unhashable_identity_and_family_do_not_raise(self):
        value = copy.deepcopy(self.taxonomy)
        value["domains"][0]["id"] = []
        value["domains"][1]["family"] = []
        self.assertTrue(validate_taxonomy(value))

    def test_schema_declares_fixed_domain_bounds_and_closed_objects(self):
        schema_path = ROOT / "docs/assurance/UEM_100_DOMAIN_TAXONOMY.schema.json"
        schema = json.loads(schema_path.read_text(encoding="utf-8"))
        self.assertEqual(schema["properties"]["domain_count"]["const"], 100)
        domain_schema = schema["properties"]["domains"]
        self.assertEqual(domain_schema["minItems"], 100)
        self.assertEqual(domain_schema["maxItems"], 100)
        self.assertFalse(schema["additionalProperties"])
        self.assertFalse(domain_schema["items"]["additionalProperties"])

    def test_non_object_root_is_rejected(self):
        self.assertEqual(validate_taxonomy([]), ["taxonomy must be an object"])


if __name__ == "__main__":
    unittest.main()
