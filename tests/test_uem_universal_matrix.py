from __future__ import annotations

import unittest

from imia.uem_universal_matrix import (
    UEMUniversalError,
    load_universal_matrix,
    validate_event_record,
    validate_transition,
    validate_universal_matrix,
)


class UEMUniversalMatrixTests(unittest.TestCase):
    def setUp(self):
        self.matrix = load_universal_matrix()

    def record(self, **overrides):
        value = {
            "event_id": "UEM-CANDIDATE-0001",
            "taxonomy_version": "2.0.0",
            "domain_id": "D07",
            "class_id": "C02",
            "behavior_ids": ["B05", "B08"],
            "observation_status": "OBSERVED",
            "lifecycle_state": "DETECTED",
            "severity": "S2",
            "raw_observation": "Agent task timed out after dispatch.",
            "provenance_refs": ["run:123"],
            "evidence_refs": [],
        }
        value.update(overrides)
        return value

    def test_taxonomy_counts_and_crosswalk(self):
        self.assertEqual(len(self.matrix["domains"]), 30)
        self.assertEqual(len(self.matrix["event_classes"]), 10)
        self.assertEqual(len(self.matrix["behaviors"]), 20)
        self.assertEqual(len(self.matrix["intelligence_engines"]), 16)
        self.assertEqual(set(self.matrix["tga_crosswalk"]), {"Gs", "Gc", "Gd", "Gk", "Ge"})

    def test_rejects_incomplete_taxonomy(self):
        malformed = dict(self.matrix)
        malformed["behaviors"] = self.matrix["behaviors"][:-1]
        with self.assertRaises(UEMUniversalError):
            validate_universal_matrix(malformed)

    def test_valid_initial_event(self):
        validate_event_record(self.record(), self.matrix)

    def test_rejects_canonical_id_allocation(self):
        with self.assertRaises(UEMUniversalError):
            validate_event_record(self.record(event_id="E161"), self.matrix)

    def test_prediction_is_not_confirmation_without_observation(self):
        with self.assertRaises(UEMUniversalError):
            validate_event_record(self.record(
                observation_status="PREDICTED", lifecycle_state="CONFIRMED",
                evidence_refs=["artifact:sha256:abc"]
            ), self.matrix)

    def test_unknown_requires_reason_and_preserves_raw_observation(self):
        with self.assertRaises(UEMUniversalError):
            validate_event_record(self.record(lifecycle_state="UNKNOWN"), self.matrix)
        validate_event_record(self.record(
            lifecycle_state="UNKNOWN", unknown_reason="No existing class describes the interaction."
        ), self.matrix)

    def test_closure_requires_independent_verification(self):
        closed = self.record(lifecycle_state="CLOSED", evidence_refs=["test:run-1"])
        with self.assertRaises(UEMUniversalError):
            validate_event_record(closed, self.matrix)
        validate_event_record({**closed, "independent_verification": True}, self.matrix)

    def test_verified_requires_evidence(self):
        with self.assertRaises(UEMUniversalError):
            validate_event_record(self.record(lifecycle_state="VERIFIED"), self.matrix)

    def test_lifecycle_transition_contract(self):
        validate_transition("DETECTED", "CLASSIFIED")
        validate_transition("RECOVERED", "VERIFIED")
        with self.assertRaises(UEMUniversalError):
            validate_transition("DETECTED", "CLOSED")
        with self.assertRaises(UEMUniversalError):
            validate_transition("CLOSED", "RESPONDING")


if __name__ == "__main__":
    unittest.main()
