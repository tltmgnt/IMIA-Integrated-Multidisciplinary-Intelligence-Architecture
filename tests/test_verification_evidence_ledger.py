"""Synthetic integrity tests for the portable verification evidence ledger."""
import json
import unittest
from dataclasses import replace

from imia.verification_evidence_ledger import (
    VerificationEvidenceLedger, verify_audit_export,
)

H = "a" * 64
UTC = "2026-12-22T12:00:00Z"


def add(ledger, evidence_id="ev-1", **overrides):
    fields = dict(
        evidence_id=evidence_id, recorded_at_utc=UTC, problem_id="RH",
        statement_id="RH-main", statement_version=1, statement_sha256=H,
        candidate_id="candidate-1", source_sha256="b" * 64,
        artifact_sha256="c" * 64, evidence_kind="PROOF_RUN",
        outcome="OBSERVED", verification_method="Lean kernel report",
        verifier_id="runner-1", provenance_ref="run://123",
    )
    fields.update(overrides)
    return ledger.append(**fields)


class VerificationEvidenceLedgerTests(unittest.TestCase):
    def test_append_creates_genesis_linked_record(self):
        ledger, record = add(VerificationEvidenceLedger())
        self.assertEqual(record.sequence, 1)
        self.assertEqual(record.previous_record_sha256, "0" * 64)
        self.assertEqual(len(record.record_sha256), 64)
        ledger.validate()

    def test_second_record_links_to_first(self):
        ledger, first = add(VerificationEvidenceLedger())
        ledger, second = add(ledger, "ev-2")
        self.assertEqual(second.previous_record_sha256, first.record_sha256)

    def test_duplicate_evidence_id_rejected(self):
        ledger, _ = add(VerificationEvidenceLedger())
        with self.assertRaisesRegex(ValueError, "duplicate"):
            add(ledger)

    def test_invalid_timestamp_rejected(self):
        with self.assertRaises(ValueError):
            add(VerificationEvidenceLedger(), recorded_at_utc="yesterday")

    def test_naive_timestamp_rejected(self):
        with self.assertRaisesRegex(ValueError, "timezone-aware"):
            add(VerificationEvidenceLedger(), recorded_at_utc="2026-12-22T12:00:00")

    def test_bad_statement_digest_rejected(self):
        with self.assertRaises(ValueError):
            add(VerificationEvidenceLedger(), statement_sha256="bad")

    def test_verified_requires_report_digest(self):
        with self.assertRaisesRegex(ValueError, "verifier report"):
            add(VerificationEvidenceLedger(), outcome="VERIFIED")

    def test_verified_accepts_declared_report_reference(self):
        ledger, record = add(VerificationEvidenceLedger(), outcome="VERIFIED",
                             verifier_report_sha256="d" * 64)
        self.assertEqual(record.outcome, "VERIFIED")
        self.assertEqual(ledger.records[0].outcome, "VERIFIED")

    def test_unknown_outcome_rejected(self):
        with self.assertRaisesRegex(ValueError, "outcome"):
            add(VerificationEvidenceLedger(), outcome="SOLVED")

    def test_snapshot_round_trip(self):
        ledger, _ = add(VerificationEvidenceLedger())
        restored = VerificationEvidenceLedger.from_json(ledger.to_json())
        self.assertEqual(restored, ledger)

    def test_snapshot_tampering_rejected(self):
        ledger, _ = add(VerificationEvidenceLedger())
        payload = json.loads(ledger.to_json())
        payload["records"][0]["candidate_id"] = "tampered"
        with self.assertRaises(ValueError):
            VerificationEvidenceLedger.from_json(json.dumps(payload))

    def test_snapshot_schema_rejected(self):
        with self.assertRaisesRegex(ValueError, "schema"):
            VerificationEvidenceLedger.from_json('{"schema":"wrong","records":[]}')

    def test_hash_chain_reordering_rejected(self):
        ledger, _ = add(VerificationEvidenceLedger())
        ledger, _ = add(ledger, "ev-2")
        reversed_ledger = VerificationEvidenceLedger(tuple(reversed(ledger.records)))
        with self.assertRaises(ValueError):
            reversed_ledger.validate()

    def test_sequence_gap_rejected(self):
        ledger, _ = add(VerificationEvidenceLedger())
        bad = replace(ledger.records[0], sequence=2)
        altered = replace(bad, record_sha256="0" * 64)
        with self.assertRaises(ValueError):
            VerificationEvidenceLedger((altered,)).validate()

    def test_supersession_marks_prior_record(self):
        ledger, _ = add(VerificationEvidenceLedger())
        ledger, newer = add(ledger, "ev-2", supersedes_evidence_id="ev-1",
                            artifact_sha256="e" * 64)
        export = ledger.export_audit()
        self.assertEqual(export["records"][0]["lifecycle"], "SUPERSEDED")
        self.assertEqual(export["records"][1]["lifecycle"], "ACTIVE")

    def test_unknown_supersession_target_rejected(self):
        with self.assertRaisesRegex(ValueError, "must exist"):
            add(VerificationEvidenceLedger(), supersedes_evidence_id="missing")

    def test_cross_theorem_supersession_rejected(self):
        ledger, _ = add(VerificationEvidenceLedger())
        with self.assertRaisesRegex(ValueError, "another theorem"):
            add(ledger, "ev-2", supersedes_evidence_id="ev-1",
                statement_id="BSD-main")

    def test_second_successor_rejected(self):
        ledger, _ = add(VerificationEvidenceLedger())
        ledger, _ = add(ledger, "ev-2", supersedes_evidence_id="ev-1")
        with self.assertRaisesRegex(ValueError, "already has a successor"):
            add(ledger, "ev-3", supersedes_evidence_id="ev-1")

    def test_staleness_detects_statement_revision(self):
        ledger, _ = add(VerificationEvidenceLedger())
        export = ledger.export_audit(current_bindings={"statement_version": 2})
        self.assertTrue(export["records"][0]["stale"])
        self.assertEqual(export["records"][0]["stale_reasons"], ["statement_version"])

    def test_audit_export_verifies(self):
        ledger, _ = add(VerificationEvidenceLedger())
        self.assertTrue(verify_audit_export(ledger.export_audit()))

    def test_audit_export_tampering_rejected(self):
        ledger, _ = add(VerificationEvidenceLedger())
        export = ledger.export_audit()
        export["records"][0]["outcome"] = "VERIFIED"
        with self.assertRaises(ValueError):
            verify_audit_export(export)

    def test_empty_ledger_exports_valid_audit(self):
        export = VerificationEvidenceLedger().export_audit()
        self.assertTrue(verify_audit_export(export))
        self.assertEqual(export["record_count"], 0)

    def test_claim_state_is_never_mutated(self):
        ledger, _ = add(VerificationEvidenceLedger())
        export = ledger.export_audit()
        self.assertFalse(export["claim_state_mutated"])
        self.assertEqual(export["proof_validity"], "NOT_VERIFIED")
        self.assertEqual(export["theorem_resolution"], "NOT_ASSESSED")


if __name__ == "__main__":
    unittest.main()
