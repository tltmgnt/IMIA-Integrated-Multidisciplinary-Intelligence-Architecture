"""Regression tests for the six-dimensional eventuality coverage report."""
from __future__ import annotations

import copy
import json
import unittest
from pathlib import Path

from imia.eventuality_coverage import (
    COVERAGE_DIMENSIONS,
    build_coverage_report,
    render_markdown,
)

ROOT = Path(__file__).resolve().parents[1]
REGISTRY_PATH = ROOT / "research/p-vs-np/eventuality/UNIVERSAL_EVENTUALITY_REGISTRY.json"


class EventualityCoverageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.registry = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))

    def test_report_counts_all_960_cells_without_inflating_unknowns(self) -> None:
        report = build_coverage_report(self.registry)
        self.assertEqual(report["event_count"], 160)
        self.assertEqual(report["coverage_cells"], 960)
        self.assertEqual(report["pass_cells"], 0)
        self.assertEqual(report["fully_passing_event_count"], 0)
        self.assertEqual(report["mapping_status_counts"]["PARTIALLY_MAPPED"], 20)
        self.assertEqual(report["mapping_status_counts"]["UNMAPPED"], 140)
        for dimension in COVERAGE_DIMENSIONS:
            counts = report["dimensions"][dimension]["counts"]
            self.assertEqual(sum(counts.values()), 160)
            self.assertEqual(counts["NOT_IMPLEMENTED"], 160)

    def test_only_six_explicit_passes_make_one_event_fully_passing(self) -> None:
        registry = copy.deepcopy(self.registry)
        row = registry["events"][0]
        row["mapping_status"] = "VERIFIED"
        row["source_component"] = "src/imia/example_handler.py"
        row["transition_guard_ref"] = "guard:example"
        row["rust_handler_ref"] = "handler:example"
        row["test_refs"] = ["rust-test:example"]
        row["tested_commit"] = "a" * 40
        for dimension in COVERAGE_DIMENSIONS:
            row["coverage"][dimension] = "PASS"
        report = build_coverage_report(registry)
        self.assertEqual(report["fully_passing_event_ids"], ["E001"])
        self.assertEqual(report["pass_cells"], 6)
        self.assertEqual(report["dimensions"]["detection"]["pass_count"], 1)

    def test_non_pass_states_are_reported_as_gaps(self) -> None:
        registry = copy.deepcopy(self.registry)
        registry["events"][4]["coverage"]["recovery"] = "BLOCKED"
        report = build_coverage_report(registry)
        self.assertEqual(
            report["dimensions"]["recovery"]["non_pass_event_ids"]["BLOCKED"],
            ["E005"],
        )
        self.assertEqual(report["fully_passing_event_count"], 0)

    def test_rejects_missing_duplicate_or_reordered_event_ids(self) -> None:
        for mutation in ("missing", "duplicate", "reordered"):
            registry = copy.deepcopy(self.registry)
            if mutation == "missing":
                registry["events"].pop()
            elif mutation == "duplicate":
                registry["events"][1]["event_id"] = "E001"
            else:
                registry["events"][0], registry["events"][1] = (
                    registry["events"][1],
                    registry["events"][0],
                )
            with self.subTest(mutation=mutation), self.assertRaises(ValueError):
                build_coverage_report(registry)

    def test_rejects_unknown_status_instead_of_treating_it_as_pass(self) -> None:
        registry = copy.deepcopy(self.registry)
        registry["events"][0]["coverage"]["governance"] = "VERIFIED"
        with self.assertRaises(ValueError):
            build_coverage_report(registry)


    def test_rejects_pass_for_unmapped_or_partially_mapped_event(self) -> None:
        for mapping in ("UNMAPPED", "PARTIALLY_MAPPED"):
            registry = copy.deepcopy(self.registry)
            row = registry["events"][0]
            row["mapping_status"] = mapping
            row["coverage"]["detection"] = "PASS"
            row["test_refs"] = ["rust-test:example"]
            row["tested_commit"] = "a" * 40
            with self.subTest(mapping=mapping), self.assertRaises(ValueError):
                build_coverage_report(registry)

    def test_rejects_verified_mapping_without_all_six_passes(self) -> None:
        registry = copy.deepcopy(self.registry)
        row = registry["events"][0]
        row["mapping_status"] = "VERIFIED"
        row["source_component"] = "src/handler.rs"
        row["transition_guard_ref"] = "guard:example"
        row["rust_handler_ref"] = "handler:example"
        row["test_refs"] = ["rust-test:example"]
        row["tested_commit"] = "a" * 40
        with self.assertRaises(ValueError):
            build_coverage_report(registry)

    def test_markdown_report_is_deterministic_and_disclaims_assurance(self) -> None:
        report = build_coverage_report(self.registry)
        rendered = render_markdown(report)
        self.assertEqual(rendered, render_markdown(report))
        self.assertIn("960", rendered)
        self.assertIn("does not independently verify runtime behavior", rendered)


if __name__ == "__main__":
    unittest.main()
