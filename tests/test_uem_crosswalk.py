from __future__ import annotations

import copy
import json
import unittest
from pathlib import Path

from tools.validate_uem_crosswalk import validate_crosswalk

ROOT = Path(__file__).resolve().parents[1]
CROSSWALK = ROOT / "docs/assurance/UEM_100_DOMAIN_CROSSWALK.json"
TAXONOMY = ROOT / "docs/assurance/UEM_100_DOMAIN_TAXONOMY.json"
MATRIX = ROOT / "docs/UEE_EVENTUALITY_MATRIX_V1.json"
CATALOG = ROOT / "research/p-vs-np/eventuality/EVENTUALITY_CATALOG.json"


class UEMCrosswalkTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.crosswalk = json.loads(CROSSWALK.read_text(encoding="utf-8"))
        cls.taxonomy = json.loads(TAXONOMY.read_text(encoding="utf-8"))
        cls.matrix = json.loads(MATRIX.read_text(encoding="utf-8"))
        cls.catalog = json.loads(CATALOG.read_text(encoding="utf-8"))

    def validate(self, value):
        return validate_crosswalk(value, self.taxonomy, self.matrix, self.catalog)

    def test_initial_crosswalk_preserves_all_100_domains_as_unmapped(self):
        self.assertEqual(len(self.crosswalk["domains"]), 100)
        self.assertEqual(self.crosswalk["mapped_domain_count"], 0)
        self.assertEqual(self.validate(self.crosswalk), [])
        self.assertTrue(all(row["mapping_status"] == "UNMAPPED" and not row["mappings"] for row in self.crosswalk["domains"]))

    def test_approved_mapping_requires_reviewer_timestamp_and_evidence(self):
        value = copy.deepcopy(self.crosswalk)
        value["domains"][0]["mappings"] = [{
            "mapping_id": "UEM-MAP-TEST-001",
            "target_kind": "operational_scenario",
            "target_id": self.matrix["scenarios"][0]["id"],
            "relationship": "direct",
            "status": "APPROVED",
            "rationale": "Test fixture demonstrating the explicit review gate.",
            "evidence_refs": [],
            "reviewed_by": None,
            "reviewed_at": None
        }]
        value["domains"][0]["mapping_status"] = "MAPPED"
        value["mapped_domain_count"] = 1
        errors = self.validate(value)
        self.assertTrue(any("requires reviewed_by" in e for e in errors))
        self.assertTrue(any("requires reviewed_at" in e for e in errors))
        self.assertTrue(any("requires evidence_refs" in e for e in errors))

    def test_valid_explicit_approval_is_accepted_as_mapping_not_coverage(self):
        value = copy.deepcopy(self.crosswalk)
        value["domains"][0]["mappings"] = [{
            "mapping_id": "UEM-MAP-TEST-002",
            "target_kind": "operational_scenario",
            "target_id": self.matrix["scenarios"][0]["id"],
            "relationship": "supporting",
            "status": "APPROVED",
            "rationale": "Test fixture only; not a production semantic assertion.",
            "evidence_refs": ["test-fixture:review-record"],
            "reviewed_by": "independent-reviewer",
            "reviewed_at": "2026-12-31T00:00:00Z"
        }]
        value["domains"][0]["mapping_status"] = "MAPPED"
        value["mapped_domain_count"] = 1
        self.assertEqual(self.validate(value), [])

    def test_unknown_scenario_and_event_ids_are_rejected(self):
        for kind, target in (("operational_scenario", "NOPE"), ("canonical_event", "E999")):
            value = copy.deepcopy(self.crosswalk)
            value["domains"][0]["mappings"] = [{
                "mapping_id": f"UEM-MAP-TEST-{kind}",
                "target_kind": kind,
                "target_id": target,
                "relationship": "direct",
                "status": "PROPOSED",
                "rationale": "Test invalid target.",
                "evidence_refs": ["test:record"],
                "reviewed_by": None,
                "reviewed_at": None
            }]
            value["domains"][0]["mapping_status"] = "PROPOSED"
            self.assertTrue(any("does not exist" in e for e in self.validate(value)))

    def test_duplicate_mapping_ids_are_rejected_globally(self):
        value = copy.deepcopy(self.crosswalk)
        mapping = {
            "mapping_id": "UEM-MAP-DUPLICATE",
            "target_kind": "operational_scenario",
            "target_id": self.matrix["scenarios"][0]["id"],
            "relationship": "overlap",
            "status": "PROPOSED",
            "rationale": "Duplicate ID test.",
            "evidence_refs": ["test:record"],
            "reviewed_by": None,
            "reviewed_at": None
        }
        value["domains"][0]["mappings"] = [copy.deepcopy(mapping)]
        value["domains"][0]["mapping_status"] = "PROPOSED"
        value["domains"][1]["mappings"] = [copy.deepcopy(mapping)]
        value["domains"][1]["mapping_status"] = "PROPOSED"
        self.assertTrue(any("globally unique" in e for e in self.validate(value)))

    def test_mapping_status_cannot_be_promoted_without_approval(self):
        value = copy.deepcopy(self.crosswalk)
        value["domains"][0]["mapping_status"] = "MAPPED"
        self.assertTrue(any("must be UNMAPPED" in e for e in self.validate(value)))

    def test_source_domain_order_and_identity_are_enforced(self):
        value = copy.deepcopy(self.crosswalk)
        value["domains"][0], value["domains"][1] = value["domains"][1], value["domains"][0]
        self.assertTrue(any("preserve taxonomy order" in e for e in self.validate(value)))

    def test_policy_cannot_disable_human_review_or_evidence(self):
        value = copy.deepcopy(self.crosswalk)
        value["mapping_policy"]["approval_requires_human_reviewer"] = False
        self.assertTrue(any("fail-closed rules" in e for e in self.validate(value)))

    def test_unhashable_mapping_fields_return_errors_without_crashing(self):
        value = copy.deepcopy(self.crosswalk)
        value["domains"][0]["mappings"] = [{
            "mapping_id": "UEM-MAP-MALFORMED-001",
            "target_kind": [],
            "target_id": [],
            "relationship": [],
            "status": [],
            "rationale": "Malformed values must be rejected safely.",
            "evidence_refs": [],
            "reviewed_by": None,
            "reviewed_at": None
        }]
        value["domains"][0]["mapping_status"] = "PROPOSED"
        self.assertTrue(self.validate(value))

    def test_malformed_rows_return_errors_without_crashing(self):
        value = copy.deepcopy(self.crosswalk)
        value["domains"][0] = None
        self.assertTrue(self.validate(value))


if __name__ == "__main__":
    unittest.main()
