"""Regression tests for fail-closed UEM-Ω event intake."""
from __future__ import annotations

import unittest

from tools.uem_omega_event_intake import (
    EventIntakeError,
    ingest_observation,
    verify_record_digest,
)


BASE = {
    "source_id": "sensor-17",
    "observed_at": "2026-12-31T10:30:00Z",
    "source_trust": "TRUSTED",
    "severity": "S2",
    "description": "A reproducible test observation.",
    "candidate_class": "TEMPORAL",
    "evidence_refs": ["artifact:sha256:abc123"],
}


class EventIntakeTests(unittest.TestCase):
    def test_trusted_evidenced_candidate_requires_review_not_acceptance(self):
        record = ingest_observation(BASE)
        self.assertEqual(record.disposition, "REVIEW_REQUIRED")
        self.assertEqual(record.semantic_review_status, "NOT_REVIEWED")
        self.assertEqual(record.tect_x_decision, "NOT_EVALUATED")
        self.assertEqual(record.coverage_status, "NOT_ASSESSED")
        self.assertIsNone(record.canonical_event_id)
        self.assertIsNone(record.operational_scenario_id)

    def test_unknown_or_untrusted_source_is_quarantined(self):
        for trust in ("UNKNOWN", "UNTRUSTED"):
            payload = dict(BASE, source_trust=trust)
            self.assertEqual(ingest_observation(payload).disposition, "QUARANTINE")

    def test_missing_evidence_is_quarantined(self):
        self.assertEqual(
            ingest_observation(dict(BASE, evidence_refs=[])).disposition, "QUARANTINE"
        )

    def test_unknown_semantics_are_quarantined(self):
        self.assertEqual(
            ingest_observation(dict(BASE, candidate_class="UNKNOWN")).disposition,
            "QUARANTINE",
        )

    def test_critical_severity_is_quarantined_for_escalation(self):
        record = ingest_observation(dict(BASE, severity="S4"))
        self.assertEqual(record.disposition, "QUARANTINE")
        self.assertTrue(any("critical severity" in item for item in record.disposition_reasons))

    def test_timestamp_requires_timezone(self):
        with self.assertRaises(EventIntakeError):
            ingest_observation(dict(BASE, observed_at="2026-12-31T10:30:00"))

    def test_malformed_payloads_fail_closed(self):
        for payload in (None, [], "event", {}):
            with self.subTest(payload=payload):
                with self.assertRaises(EventIntakeError):
                    ingest_observation(payload)

    def test_invalid_and_duplicate_evidence_references_are_rejected(self):
        for evidence in ("artifact", [""], ["same", "same"], [None]):
            with self.subTest(evidence=evidence):
                with self.assertRaises(EventIntakeError):
                    ingest_observation(dict(BASE, evidence_refs=evidence))

    def test_invalid_class_trust_and_severity_are_rejected(self):
        for field, value in (
            ("candidate_class", "APPROVED"),
            ("source_trust", "MAYBE"),
            ("severity", "S9"),
        ):
            with self.subTest(field=field):
                with self.assertRaises(EventIntakeError):
                    ingest_observation(dict(BASE, **{field: value}))

    def test_unhashable_class_trust_and_severity_fail_closed(self):\n        for field in ("candidate_class", "source_trust", "severity"):\n            with self.subTest(field=field):\n                with self.assertRaises(EventIntakeError):\n                    ingest_observation(dict(BASE, **{field: []}))\n\n    def test_record_digest_detects_tampering(self):
        record = ingest_observation(BASE)
        self.assertTrue(verify_record_digest(record))
        tampered = type(record)(**{**record.__dict__, "description": "changed"})
        self.assertFalse(verify_record_digest(tampered))


if __name__ == "__main__":
    unittest.main()
