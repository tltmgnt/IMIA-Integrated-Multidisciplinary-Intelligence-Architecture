from __future__ import annotations

import copy
import json
import unittest
from pathlib import Path

from tools.report_uem_topological_gaps import (
    TGA_DIMENSIONS,
    build_uem_gap_report,
    render_markdown,
)

ROOT = Path(__file__).parents[1]


def load(path: str) -> dict:
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


class UemTopologicalGapTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.taxonomy = load("docs/assurance/UEM_100_DOMAIN_TAXONOMY.json")
        cls.crosswalk = load("docs/assurance/UEM_100_DOMAIN_CROSSWALK.json")
        cls.scenarios = load("docs/UEE_EVENTUALITY_MATRIX_V1.json")
        cls.canonical = load("research/p-vs-np/eventuality/EVENTUALITY_CATALOG.json")

    def test_live_inventories_report_unmapped_domains_without_promotion(self):
        report = build_uem_gap_report(
            self.taxonomy, self.crosswalk, self.scenarios, self.canonical
        )
        self.assertEqual(report["source_inventory_counts"], {
            "taxonomy_domains": 100,
            "operational_scenarios": 140,
            "canonical_events": 160,
        })
        self.assertEqual(report["mapping_status_counts"]["UNMAPPED"], 100)
        self.assertEqual(report["topology"]["approved_edges"], 0)
        self.assertEqual(report["topology"]["domains_without_approved_edges"], 100)
        self.assertEqual(report["topology"]["approved_domain_connectivity_fraction"], 0.0)
        self.assertTrue(all(
            item["status"] == "NOT_ASSESSED"
            for item in report["tga_dimensions"].values()
        ))
        self.assertTrue(all(
            row["open_tga_dimensions"] == list(TGA_DIMENSIONS)
            for row in report["domain_reports"]
        ))

    def test_proposed_mapping_is_not_an_approved_topology_edge(self):
        taxonomy = {"domains": [{"id": "UEM-D001", "family": "structural", "name": "Component"}]}
        crosswalk = {
            "domain_count": 1, "mapped_domain_count": 0,
            "domains": [{
                "taxonomy_domain_id": "UEM-D001",
                "mapping_status": "PROPOSED",
                "mappings": [{
                    "target_kind": "operational_scenario", "target_id": "A01",
                    "status": "PROPOSED",
                }],
            }],
        }
        scenarios = {"scenarios": [{"id": "A01"}]}
        canonical = {"events": [{"event_id": "E001"}]}
        report = build_uem_gap_report(taxonomy, crosswalk, scenarios, canonical)
        self.assertEqual(report["topology"]["proposed_edges"], 1)
        self.assertEqual(report["topology"]["approved_edges"], 0)
        self.assertEqual(report["topology"]["domains_without_approved_edges"], 1)

    def test_approved_mapping_requires_exact_target_and_is_counted(self):
        taxonomy = {"domains": [{"id": "UEM-D001", "family": "structural", "name": "Component"}]}
        crosswalk = {
            "domain_count": 1, "mapped_domain_count": 1,
            "domains": [{
                "taxonomy_domain_id": "UEM-D001",
                "mapping_status": "MAPPED",
                "mappings": [{
                    "target_kind": "canonical_event", "target_id": "E001",
                    "status": "APPROVED",
                }],
            }],
        }
        report = build_uem_gap_report(
            taxonomy, crosswalk, {"scenarios": [{"id": "A01"}]},
            {"events": [{"event_id": "E001"}]},
        )
        self.assertEqual(report["topology"]["approved_edges"], 1)
        self.assertEqual(report["topology"]["domains_with_approved_edges"], 1)
        self.assertEqual(report["mapping_status_counts"]["MAPPED"], 1)
        self.assertTrue(all(
            item["status"] == "NOT_ASSESSED"
            for item in report["tga_dimensions"].values()
        ))

    def test_unknown_target_is_rejected(self):
        crosswalk = copy.deepcopy(self.crosswalk)
        crosswalk["domains"][0] = {
            "taxonomy_domain_id": self.taxonomy["domains"][0]["id"],
            "mapping_status": "PROPOSED",
            "mappings": [{
                "target_kind": "canonical_event", "target_id": "E999",
                "status": "PROPOSED",
            }],
        }
        with self.assertRaisesRegex(ValueError, "unknown canonical_event target"):
            build_uem_gap_report(
                self.taxonomy, crosswalk, self.scenarios, self.canonical
            )

    def test_duplicate_targets_are_rejected(self):
        taxonomy = {"domains": [{"id": "UEM-D001"}]}
        mapping = {
            "target_kind": "operational_scenario", "target_id": "A01",
            "status": "PROPOSED",
        }
        crosswalk = {
            "domain_count": 1, "mapped_domain_count": 0,
            "domains": [{
                "taxonomy_domain_id": "UEM-D001", "mapping_status": "PROPOSED",
                "mappings": [mapping, dict(mapping)],
            }],
        }
        with self.assertRaisesRegex(ValueError, "duplicate mapping target"):
            build_uem_gap_report(
                taxonomy, crosswalk, {"scenarios": [{"id": "A01"}]},
                {"events": [{"event_id": "E001"}]},
            )

    def test_markdown_report_discloses_non_assessment(self):
        report = build_uem_gap_report(
            self.taxonomy, self.crosswalk, self.scenarios, self.canonical
        )
        rendered = render_markdown(report)
        self.assertIn("UEM Topological Gap Report", rendered)
        self.assertIn("NOT_ASSESSED", rendered)
        self.assertIn("does not infer mappings", rendered)


if __name__ == "__main__":
    unittest.main()
