import hashlib
import unittest
from datetime import datetime, timezone

from imia.autonomous_experimental_evidence_verification import (
    AutonomousExperimentalEvidenceVerifier, EvidenceVerificationError
)


def sha(text):
    return hashlib.sha256(text.encode()).hexdigest()


def fixture():
    events = [
        {"event_id": "start", "event_type": "EXECUTION_STARTED", "occurred_at": "2026-01-01T09:00:00Z"},
        {"event_id": "cal", "event_type": "INSTRUMENT_CALIBRATED", "occurred_at": "2026-01-01T09:01:00Z",
         "calibration": {"instrument_id": "I-1"}},
        {"event_id": "obs-event", "event_type": "OBSERVATION_RECORDED", "occurred_at": "2026-01-01T09:02:00Z",
         "observation": {"measurement_id": "M-1"}},
        {"event_id": "done", "event_type": "EXECUTION_COMPLETED", "occurred_at": "2026-01-01T09:03:00Z"},
    ]
    obs = {"measurement_id": "M-1", "value": 2.5, "unit": "mm", "origin": "ACTUAL",
           "source_artifact_ref": "artifact://run/data.csv", "source_artifact_sha256": sha("data")}
    execution = {"schema": "imia.experimental-execution-monitoring/1.0", "report_id": "m38-1",
        "events": events, "observations": [obs], "protocol_deviations": [],
        "execution": {"state": "COMPLETED_PENDING_REVIEW"},
        "evidence_governance": {"status": "RAW_EXECUTION_EVIDENCE_PENDING_VERIFICATION",
                                "scientific_findings_accepted": False}}
    artifact = [{"artifact_ref": obs["source_artifact_ref"], "sha256": obs["source_artifact_sha256"],
        "verified_by": "trusted-ingestor", "verified_at": "2026-01-01T10:00:00Z",
        "verification_method": "SHA256_OVER_RECEIVED_BYTES", "byte_length": 4,
        "status": "VERIFIED_BYTES_MATCH"}]
    measurement = [{"measurement_id": "M-1", "observation_event_id": "obs-event",
        "reviewer": "reviewer-a", "reviewed_at": "2026-01-01T10:01:00Z",
        "status": "VERIFIED", "unit_check": "PASS", "instrument_id": "I-1"}]
    protocol = {"reviewer": "reviewer-b", "reviewed_at": "2026-01-01T10:02:00Z",
                "status": "COMPLIANT", "reviewed_deviation_ids": []}
    stats = {"status": "VERIFIED", "method": "two_sample_t_test", "analysis_plan_ref": "plan://v1",
        "analyst": "analyst-a", "performed_at": "2026-01-01T10:03:00Z", "primary_outcome": "yield",
        "dataset_sha256": sha("dataset"), "effect_estimate": 1.2,
        "confidence_interval": {"lower": 0.2, "upper": 2.2, "level": 0.95}, "p_value": 0.04}
    repro = {"status": "REPRODUCED", "reviewer": "replicator", "reproduction_artifact_ref": "artifact://replica",
        "reproduction_artifact_sha256": sha("replica"), "reproduced_at": "2026-01-02T10:00:00Z", "notes": "Independent rerun"}
    alternatives = {"reviewer": "reviewer-c", "reviewed_at": "2026-01-02T11:00:00Z",
        "alternatives": [{"alternative_id": "A1", "description": "instrument drift",
                         "assessment": "Calibration records reviewed", "status": "DISFAVORED"}]}
    return execution, artifact, measurement, protocol, stats, repro, alternatives


class TestM39EvidenceVerification(unittest.TestCase):
    def setUp(self):
        self.v = AutonomousExperimentalEvidenceVerifier()
        self.args = fixture()

    def run_case(self, **changes):
        names = ["execution_report", "artifact_verification_records", "measurement_reviews",
                 "protocol_review", "statistical_review", "reproducibility_review",
                 "competing_explanations_review"]
        args = dict(zip(names, self.args))
        args.update(changes)
        return self.v.adjudicate(**args, now=datetime(2026, 1, 3, tzinfo=timezone.utc))

    def test_complete_package_reaches_pending_adjudication_only(self):
        r = self.run_case()
        self.assertEqual(r["adjudication"]["state"], "VERIFIED_EVIDENCE_PENDING_ADJUDICATION")
        self.assertFalse(r["adjudication"]["scientific_claim_accepted"])
        self.assertFalse(r["adjudication"]["hypothesis_updated"])
        self.assertFalse(r["adjudication"]["tect_x_transition_authorized"])

    def test_no_auto_supported_state(self):
        r = self.run_case()
        self.assertNotEqual(r["adjudication"]["state"], "SUPPORTED")
        self.assertNotIn("SUPPORTED", r["adjudication"]["state"])

    def test_missing_artifact_attestation_blocks(self):
        r = self.run_case(artifact_verification_records=[])
        self.assertEqual(r["adjudication"]["state"], "INCOMPLETE")

    def test_wrong_artifact_digest_blocks(self):
        records = [dict(self.args[1][0], sha256=sha("other"))]
        r = self.run_case(artifact_verification_records=records)
        self.assertFalse(r["gates"]["all_source_artifacts_have_external_verification_attestation"])

    def test_malformed_artifact_digest_rejected(self):
        records = [dict(self.args[1][0], sha256="xyz")]
        with self.assertRaises(EvidenceVerificationError):
            self.run_case(artifact_verification_records=records)

    def test_missing_artifact_metadata_rejected(self):
        with self.assertRaises(EvidenceVerificationError):
            self.run_case(artifact_verification_records=[{"artifact_ref": "x"}])

    def test_artifact_status_must_be_verified_bytes_match(self):
        records = [dict(self.args[1][0], status="HASH_PRESENT")]
        with self.assertRaises(EvidenceVerificationError):
            self.run_case(artifact_verification_records=records)

    def test_missing_measurement_review_blocks(self):
        r = self.run_case(measurement_reviews=[])
        self.assertFalse(r["gates"]["all_measurements_individually_verified"])

    def test_rejected_measurement_blocks(self):
        reviews = [dict(self.args[2][0], status="REJECTED")]
        r = self.run_case(measurement_reviews=reviews)
        self.assertFalse(r["gates"]["all_measurements_individually_verified"])

    def test_verified_measurement_requires_unit_pass(self):
        reviews = [dict(self.args[2][0], unit_check="FAIL")]
        with self.assertRaises(EvidenceVerificationError):
            self.run_case(measurement_reviews=reviews)

    def test_unknown_measurement_review_rejected(self):
        reviews = [dict(self.args[2][0], measurement_id="unknown")]
        with self.assertRaises(EvidenceVerificationError):
            self.run_case(measurement_reviews=reviews)

    def test_duplicate_measurement_review_rejected(self):
        with self.assertRaises(EvidenceVerificationError):
            self.run_case(measurement_reviews=self.args[2] * 2)

    def test_protocol_noncompliance_blocks(self):
        review = dict(self.args[3], status="NONCOMPLIANT")
        r = self.run_case(protocol_review=review)
        self.assertFalse(r["gates"]["protocol_compliance_confirmed_and_deviations_resolved"])

    def test_protocol_review_must_cover_all_deviations(self):
        execution = dict(self.args[0], protocol_deviations=[{"deviation_id": "D1", "resolution_status": "OPEN"}])
        with self.assertRaises(EvidenceVerificationError):
            self.run_case(execution_report=execution)

    def test_open_deviation_blocks_even_if_review_says_compliant(self):
        execution = dict(self.args[0], protocol_deviations=[{"deviation_id": "D1", "resolution_status": "OPEN"}])
        review = dict(self.args[3], reviewed_deviation_ids=["D1"])
        r = self.run_case(execution_report=execution, protocol_review=review)
        self.assertFalse(r["gates"]["protocol_compliance_confirmed_and_deviations_resolved"])

    def test_unverified_statistics_block(self):
        stats = dict(self.args[4], status="REPORTED")
        r = self.run_case(statistical_review=stats)
        self.assertFalse(r["gates"]["statistical_analysis_reviewed"])

    def test_invalid_confidence_interval_rejected(self):
        stats = dict(self.args[4], confidence_interval={"lower": 3, "upper": 4, "level": .95})
        with self.assertRaises(EvidenceVerificationError):
            self.run_case(statistical_review=stats)

    def test_invalid_p_value_rejected(self):
        stats = dict(self.args[4], p_value=1.5)
        with self.assertRaises(EvidenceVerificationError):
            self.run_case(statistical_review=stats)

    def test_not_reproduced_blocks(self):
        repro = dict(self.args[5], status="NOT_REPRODUCED")
        r = self.run_case(reproducibility_review=repro)
        self.assertFalse(r["gates"]["independent_reproduction_reported"])

    def test_reproduction_hash_required(self):
        repro = dict(self.args[5], reproduction_artifact_sha256="bad")
        with self.assertRaises(EvidenceVerificationError):
            self.run_case(reproducibility_review=repro)

    def test_competing_explanations_required(self):
        review = dict(self.args[6], alternatives=[])
        with self.assertRaises(EvidenceVerificationError):
            self.run_case(competing_explanations_review=review)

    def test_unresolved_alternative_blocks(self):
        review = dict(self.args[6], alternatives=[dict(self.args[6]["alternatives"][0], status="UNRESOLVED")])
        r = self.run_case(competing_explanations_review=review)
        self.assertFalse(r["gates"]["competing_explanations_assessed_and_disfavored"])

    def test_duplicate_alternative_rejected(self):
        review = dict(self.args[6], alternatives=self.args[6]["alternatives"] * 2)
        with self.assertRaises(EvidenceVerificationError):
            self.run_case(competing_explanations_review=review)

    def test_m38_schema_required(self):
        execution = dict(self.args[0], schema="wrong")
        with self.assertRaises(EvidenceVerificationError):
            self.run_case(execution_report=execution)

    def test_m38_must_be_completed(self):
        execution = dict(self.args[0], execution={"state": "IN_PROGRESS"})
        with self.assertRaises(EvidenceVerificationError):
            self.run_case(execution_report=execution)

    def test_event_chronology_required(self):
        execution = dict(self.args[0], events=list(reversed(self.args[0]["events"])))
        with self.assertRaises(EvidenceVerificationError):
            self.run_case(execution_report=execution)

    def test_actual_origin_attestation_required(self):
        execution = dict(self.args[0], observations=[dict(self.args[0]["observations"][0], origin="SIMULATED")])
        with self.assertRaises(EvidenceVerificationError):
            self.run_case(execution_report=execution)

    def test_source_digest_syntax_required(self):
        obs = dict(self.args[0]["observations"][0], source_artifact_sha256="bad")
        execution = dict(self.args[0], observations=[obs])
        with self.assertRaises(EvidenceVerificationError):
            self.run_case(execution_report=execution)

    def test_upstream_binding_is_recorded(self):
        r = self.run_case()
        self.assertEqual(r["upstream"]["m38_execution_report_id"], "m38-1")
        self.assertEqual(len(r["upstream"]["m38_execution_report_digest"]), 64)

    def test_ledger_integrity(self):
        self.run_case()
        self.assertTrue(self.v.verify_ledger()["valid"])
        self.assertEqual(self.v.verify_ledger()["records"], 1)

    def test_ledger_is_append_only(self):
        self.run_case()
        with self.assertRaises(Exception):
            self.v.db.execute("DELETE FROM evidence_verification_reports")

    def test_inconclusive_review_is_preserved(self):
        review = dict(self.args[5], status="INCONCLUSIVE")
        r = self.run_case(reproducibility_review=review)
        self.assertEqual(r["adjudication"]["state"], "INCONCLUSIVE")


if __name__ == "__main__":
    unittest.main()
