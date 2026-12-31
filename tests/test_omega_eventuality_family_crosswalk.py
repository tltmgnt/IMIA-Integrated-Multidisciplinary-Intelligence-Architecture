from __future__ import annotations

import copy
import json
import unittest

from scripts.validate_omega_eventuality_family_crosswalk import (
    CROSSWALK_PATH,
    MATRIX_PATH,
    validate,
)


class OmegaEventualityFamilyCrosswalkTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.matrix_bytes = MATRIX_PATH.read_bytes()
        cls.matrix = json.loads(cls.matrix_bytes)
        cls.crosswalk = json.loads(CROSSWALK_PATH.read_text(encoding="utf-8"))

    def test_all_24_families_resolve_to_existing_operational_scenarios(self) -> None:
        self.assertEqual(24, len(self.crosswalk["families"]))
        self.assertEqual([], validate(self.crosswalk, self.matrix, self.matrix_bytes))
        self.assertEqual(140, len(self.matrix["scenarios"]))
        for family in self.crosswalk["families"]:
            self.assertTrue(family["candidate_scenario_refs"])
            self.assertTrue(set(family["candidate_scenario_refs"]).issubset(
                {item["id"] for item in self.matrix["scenarios"]}
            ))

    def test_candidate_overlay_never_promotes_canonical_mappings_or_coverage(self) -> None:
        for family in self.crosswalk["families"]:
            self.assertEqual([], family["canonical_event_links"])
            self.assertEqual("UNREVIEWED", family["mapping_status"])
            self.assertEqual("NOT_ESTABLISHED", family["coverage_status"])

    def test_source_matrix_change_invalidates_crosswalk(self) -> None:
        changed = self.matrix_bytes + b" "
        errors = validate(self.crosswalk, self.matrix, changed)
        self.assertTrue(any("source digest mismatch" in error for error in errors))

    def test_unknown_scenario_reference_is_rejected(self) -> None:
        bad = copy.deepcopy(self.crosswalk)
        bad["families"][0]["candidate_scenario_refs"].append("Z99")
        self.assertTrue(any("scenario references" in error for error in
                            validate(bad, self.matrix, self.matrix_bytes)))

    def test_duplicate_or_reordered_family_ids_are_rejected(self) -> None:
        bad = copy.deepcopy(self.crosswalk)
        bad["families"][1]["family_id"] = bad["families"][0]["family_id"]
        self.assertTrue(any("family IDs" in error for error in
                            validate(bad, self.matrix, self.matrix_bytes)))

    def test_canonical_mapping_or_coverage_promotion_is_rejected(self) -> None:
        bad = copy.deepcopy(self.crosswalk)
        bad["families"][0]["canonical_event_links"] = [{"event_id": "E001"}]
        bad["families"][1]["coverage_status"] = "PASS"
        errors = validate(bad, self.matrix, self.matrix_bytes)
        self.assertTrue(any("canonical mappings" in error for error in errors))
        self.assertTrue(any("implementation coverage" in error for error in errors))


if __name__ == "__main__":
    unittest.main()
