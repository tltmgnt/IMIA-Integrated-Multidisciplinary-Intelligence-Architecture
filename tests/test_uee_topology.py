from __future__ import annotations

import copy
import json
import tempfile
import unittest
from pathlib import Path

from scripts.validate_uee_topology import build_topology

ROOT = Path(__file__).resolve().parents[1]


class UeeTopologyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.paths = {
            "catalog": ROOT / "research/p-vs-np/eventuality/EVENTUALITY_CATALOG.json",
            "registry": ROOT / "research/p-vs-np/eventuality/UNIVERSAL_EVENTUALITY_REGISTRY.json",
            "matrix": ROOT / "docs/UEE_EVENTUALITY_MATRIX_V1.json",
            "curriculum": ROOT / "curriculum/imia_omega_uee_36w.json",
        }

    def test_current_inventory_is_structurally_valid_but_assurance_blocked(self):
        report, errors = build_topology(ROOT)
        self.assertEqual(errors, [])
        self.assertEqual(report["scope"]["canonical_events"], 160)
        self.assertEqual(report["scope"]["operational_scenarios"], 140)
        self.assertEqual(report["scope"]["combined_inventory_rows"], 300)
        self.assertEqual(report["scope"]["potential_tga_cells"], 1600)
        self.assertEqual(report["scope"]["potential_lifecycle_cells"], 960)
        self.assertEqual(report["scope"]["curriculum_modules"], 48)
        self.assertEqual(report["assurance_disposition"], "BLOCKED")
        self.assertEqual(report["verified_event_mappings"], 0)
        self.assertEqual(report["lifecycle_pass_cells"], 0)
        self.assertEqual(report["tga_assessed_events"], 0)

    def test_report_does_not_conflate_tga_and_lifecycle_dimensions(self):
        report, errors = build_topology(ROOT)
        self.assertEqual(errors, [])
        self.assertEqual(len(report["tga_gap_status_counts_by_dimension"]), 10)
        self.assertEqual(len(report["lifecycle_status_counts_by_dimension"]), 6)
        self.assertNotEqual(
            set(report["tga_gap_status_counts_by_dimension"]),
            set(report["lifecycle_status_counts_by_dimension"]),
        )

    def test_duplicate_canonical_identity_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            for key, path in self.paths.items():
                target = root / path.relative_to(ROOT)
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(path.read_bytes())
            catalog_path = root / self.paths["catalog"].relative_to(ROOT)
            catalog = json.loads(catalog_path.read_text())
            catalog["events"][1]["event_id"] = "E001"
            catalog_path.write_text(json.dumps(catalog))
            _, errors = build_topology(root)
            self.assertTrue(any("canonical catalog" in error for error in errors))

    def test_verified_mapping_requires_all_six_lifecycle_passes(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            for key, path in self.paths.items():
                target = root / path.relative_to(ROOT)
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(path.read_bytes())
            registry_path = root / self.paths["registry"].relative_to(ROOT)
            registry = json.loads(registry_path.read_text())
            registry["events"][0]["mapping_status"] = "VERIFIED"
            registry_path.write_text(json.dumps(registry))
            _, errors = build_topology(root)
            self.assertTrue(any("VERIFIED mapping lacks six-dimensional PASS" in error for error in errors))

    def test_operational_namespace_cannot_collide_with_canonical(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            for key, path in self.paths.items():
                target = root / path.relative_to(ROOT)
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(path.read_bytes())
            matrix_path = root / self.paths["matrix"].relative_to(ROOT)
            matrix = json.loads(matrix_path.read_text())
            matrix["scenarios"][0]["id"] = "E001"
            matrix_path.write_text(json.dumps(matrix))
            _, errors = build_topology(root)
            self.assertTrue(any("outside A01-L10 / X01-X20" in error for error in errors))

    def test_curriculum_must_contain_all_48_unique_modules(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            for key, path in self.paths.items():
                target = root / path.relative_to(ROOT)
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(path.read_bytes())
            curriculum_path = root / self.paths["curriculum"].relative_to(ROOT)
            curriculum = json.loads(curriculum_path.read_text())
            curriculum["milestones"][0]["modules"][0]["module_id"] = "M1.2"
            curriculum_path.write_text(json.dumps(curriculum))
            _, errors = build_topology(root)
            self.assertTrue(any("M1.1-M12.4 exactly once" in error for error in errors))


if __name__ == "__main__":
    unittest.main()
