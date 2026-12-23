"""Independent evidence review and result-adjudication package for IMIA M39.

This module validates consistency and completeness of externally supplied review
attestations. It does not fetch artifact bytes, independently rerun analyses,
or accept scientific findings.
"""
import hashlib
import json
import re
import sqlite3
import uuid
from datetime import datetime, timezone

GENESIS = "0" * 64
HEX64 = re.compile(r"^[0-9a-f]{64}$")
ARTIFACT_STATUS = "VERIFIED_BYTES_MATCH"
MEASUREMENT_STATUSES = {"VERIFIED", "REJECTED", "INCONCLUSIVE"}
REPRO_STATUSES = {"REPRODUCED", "NOT_REPRODUCED", "INCONCLUSIVE"}


class EvidenceVerificationError(ValueError):
    """Invalid evidence-verification or adjudication input."""


def _json(value):
    try:
        return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)
    except (TypeError, ValueError):
        raise EvidenceVerificationError("input must be finite JSON-compatible data")


def _digest(value):
    return hashlib.sha256(_json(value).encode("utf-8")).hexdigest()


def _text(value, name):
    if not isinstance(value, str) or not value.strip():
        raise EvidenceVerificationError(name + " must be non-empty text")
    return value.strip()


def _sha(value, name):
    if not isinstance(value, str) or not HEX64.fullmatch(value):
        raise EvidenceVerificationError(name + " must be a lowercase 64-character SHA-256")
    return value


def _time(value, name):
    if not isinstance(value, str):
        raise EvidenceVerificationError(name + " must be timezone-aware ISO-8601")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        raise EvidenceVerificationError(name + " must be timezone-aware ISO-8601")
    if parsed.tzinfo is None:
        raise EvidenceVerificationError(name + " must include a timezone")
    return parsed.astimezone(timezone.utc).isoformat()


def _number(value, name):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise EvidenceVerificationError(name + " must be numeric")
    if value != value or value in (float("inf"), float("-inf")):
        raise EvidenceVerificationError(name + " must be finite")
    return float(value)


class AutonomousExperimentalEvidenceVerifier:
    """Build a gated, auditable review package without accepting discoveries."""

    def __init__(self, path=":memory:"):
        self.db = sqlite3.connect(path)
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS evidence_verification_reports (
          seq INTEGER PRIMARY KEY AUTOINCREMENT, report_id TEXT UNIQUE NOT NULL,
          report_json TEXT NOT NULL, previous_hash TEXT NOT NULL,
          record_hash TEXT NOT NULL, created_at TEXT NOT NULL
        );
        CREATE TRIGGER IF NOT EXISTS evidence_reports_no_update
        BEFORE UPDATE ON evidence_verification_reports
        BEGIN SELECT RAISE(ABORT, 'append-only evidence verification ledger'); END;
        CREATE TRIGGER IF NOT EXISTS evidence_reports_no_delete
        BEFORE DELETE ON evidence_verification_reports
        BEGIN SELECT RAISE(ABORT, 'append-only evidence verification ledger'); END;
        """)
        self.db.commit()

    @staticmethod
    def validate_execution_report(report):
        if not isinstance(report, dict) or report.get("schema") != "imia.experimental-execution-monitoring/1.0":
            raise EvidenceVerificationError("valid M38 execution-monitoring report required")
        if not _text(report.get("report_id"), "M38 report_id"):
            raise EvidenceVerificationError("M38 report_id is required")
        if report.get("evidence_governance", {}).get("status") != "RAW_EXECUTION_EVIDENCE_PENDING_VERIFICATION":
            raise EvidenceVerificationError("M38 report must be in raw-evidence-pending-verification state")
        if report.get("evidence_governance", {}).get("scientific_findings_accepted") is not False:
            raise EvidenceVerificationError("M38 report must not already accept scientific findings")
        if report.get("execution", {}).get("state") != "COMPLETED_PENDING_REVIEW":
            raise EvidenceVerificationError("M38 execution must be completed and pending review")
        observations = report.get("observations")
        if not isinstance(observations, list) or not observations:
            raise EvidenceVerificationError("completed M38 report must contain observations")
        events = report.get("events")
        if not isinstance(events, list) or not events:
            raise EvidenceVerificationError("M38 event history is required")
        ids = [e.get("event_id") for e in events if isinstance(e, dict)]
        if len(ids) != len(events) or any(not isinstance(x, str) or not x for x in ids) or len(set(ids)) != len(ids):
            raise EvidenceVerificationError("M38 event IDs must be present and unique")
        try:
            ordered = sorted(events, key=lambda e: _time(e.get("occurred_at"), "event.occurred_at"))
        except AttributeError:
            raise EvidenceVerificationError("M38 events must be objects")
        if events != ordered:
            raise EvidenceVerificationError("M38 events must be chronologically ordered")
        if events[-1].get("event_type") != "EXECUTION_COMPLETED":
            raise EvidenceVerificationError("M38 completion event must be final")
        event_observations = [e.get("observation") for e in events if e.get("event_type") == "OBSERVATION_RECORDED"]
        if len(event_observations) != len(observations):
            raise EvidenceVerificationError("M38 event and observation counts do not agree")
        for obs in observations:
            if not isinstance(obs, dict) or obs.get("origin") != "ACTUAL":
                raise EvidenceVerificationError("every observation must carry ACTUAL-origin submitter attestation")
            _text(obs.get("measurement_id"), "observation.measurement_id")
            _text(obs.get("unit"), "observation.unit")
            _text(obs.get("source_artifact_ref"), "observation.source_artifact_ref")
            _sha(obs.get("source_artifact_sha256"), "observation.source_artifact_sha256")
        return observations

    @staticmethod
    def _artifact_records(observations, records):
        if not isinstance(records, list):
            raise EvidenceVerificationError("artifact_verification_records must be a list")
        required = ("artifact_ref", "sha256", "verified_by", "verified_at",
                    "verification_method", "byte_length")
        by_key = {}
        for record in records:
            if not isinstance(record, dict):
                raise EvidenceVerificationError("artifact verification records must be objects")
            for key in required:
                if record.get(key) is None or record.get(key) == "":
                    raise EvidenceVerificationError("artifact verification record missing " + key)
            ref = _text(record["artifact_ref"], "artifact_ref")
            digest = _sha(record["sha256"], "artifact.sha256")
            _text(record["verified_by"], "artifact.verified_by")
            _time(record["verified_at"], "artifact.verified_at")
            _text(record["verification_method"], "artifact.verification_method")
            length = record["byte_length"]
            if isinstance(length, bool) or not isinstance(length, int) or length < 0:
                raise EvidenceVerificationError("artifact.byte_length must be a non-negative integer")
            if record.get("status") != ARTIFACT_STATUS:
                raise EvidenceVerificationError("artifact record status must be VERIFIED_BYTES_MATCH")
            key = (ref, digest)
            if key in by_key:
                raise EvidenceVerificationError("duplicate artifact verification record")
            by_key[key] = record
        return all((o["source_artifact_ref"], o["source_artifact_sha256"]) in by_key
                   for o in observations), by_key

    @staticmethod
    def _measurement_reviews(observations, reviews):
        if not isinstance(reviews, list):
            raise EvidenceVerificationError("measurement_reviews must be a list")
        expected = {o["measurement_id"] for o in observations}
        seen = set()
        for review in reviews:
            if not isinstance(review, dict):
                raise EvidenceVerificationError("measurement review must be an object")
            mid = _text(review.get("measurement_id"), "measurement_review.measurement_id")
            if mid in seen:
                raise EvidenceVerificationError("duplicate measurement review")
            seen.add(mid)
            if mid not in expected:
                raise EvidenceVerificationError("measurement review references unknown measurement")
            _text(review.get("observation_event_id"), "measurement_review.observation_event_id")
            _text(review.get("reviewer"), "measurement_review.reviewer")
            _time(review.get("reviewed_at"), "measurement_review.reviewed_at")
            _text(review.get("instrument_id"), "measurement_review.instrument_id")
            _text(review.get("unit_check"), "measurement_review.unit_check")
            if review.get("status") not in MEASUREMENT_STATUSES:
                raise EvidenceVerificationError("measurement review status is invalid")
            if review.get("status") == "VERIFIED" and review.get("unit_check") != "PASS":
                raise EvidenceVerificationError("verified measurement requires unit_check PASS")
        return len(seen) == len(expected) and all(r.get("status") == "VERIFIED" for r in reviews)

    @staticmethod
    def _protocol_review(execution_report, review):
        if not isinstance(review, dict):
            raise EvidenceVerificationError("protocol_review is required")
        _text(review.get("reviewer"), "protocol_review.reviewer")
        _time(review.get("reviewed_at"), "protocol_review.reviewed_at")
        status = review.get("status")
        if status not in {"COMPLIANT", "NONCOMPLIANT", "INCONCLUSIVE"}:
            raise EvidenceVerificationError("protocol review status is invalid")
        deviations = execution_report.get("protocol_deviations", [])
        if not isinstance(deviations, list):
            raise EvidenceVerificationError("M38 protocol_deviations must be a list")
        known = {d.get("deviation_id") for d in deviations if isinstance(d, dict)}
        reviewed = review.get("reviewed_deviation_ids")
        if not isinstance(reviewed, list) or set(reviewed) != known:
            raise EvidenceVerificationError("protocol review must explicitly cover every deviation ID")
        unresolved = [d for d in deviations if d.get("resolution_status") not in {"RESOLVED", "ACCEPTED_WITH_RATIONALE"}]
        return status == "COMPLIANT" and not unresolved

    @staticmethod
    def _statistical_review(review):
        if not isinstance(review, dict):
            raise EvidenceVerificationError("statistical_review is required")
        for key in ("method", "analysis_plan_ref", "analyst", "performed_at", "primary_outcome"):
            _text(review.get(key), "statistical_review." + key)
        _sha(review.get("dataset_sha256"), "statistical_review.dataset_sha256")
        if review.get("status") != "VERIFIED":
            return False
        estimate = _number(review.get("effect_estimate"), "effect_estimate")
        interval = review.get("confidence_interval")
        if not isinstance(interval, dict):
            raise EvidenceVerificationError("verified statistical review requires confidence_interval")
        lower = _number(interval.get("lower"), "confidence_interval.lower")
        upper = _number(interval.get("upper"), "confidence_interval.upper")
        level = _number(interval.get("level"), "confidence_interval.level")
        if not 0 < level < 1 or lower > estimate or estimate > upper:
            raise EvidenceVerificationError("confidence interval must contain estimate and have level in (0,1)")
        if review.get("p_value") is not None and not 0 <= _number(review["p_value"], "p_value") <= 1:
            raise EvidenceVerificationError("p_value must be in [0,1]")
        return True

    @staticmethod
    def _reproducibility_review(review):
        if not isinstance(review, dict):
            raise EvidenceVerificationError("reproducibility_review is required")
        for key in ("reviewer", "reproduction_artifact_ref", "notes"):
            _text(review.get(key), "reproducibility_review." + key)
        _sha(review.get("reproduction_artifact_sha256"), "reproduction_artifact_sha256")
        _time(review.get("reproduced_at"), "reproducibility_review.reproduced_at")
        if review.get("status") not in REPRO_STATUSES:
            raise EvidenceVerificationError("reproducibility status is invalid")
        return review["status"] == "REPRODUCED"

    @staticmethod
    def _alternatives_review(review):
        if not isinstance(review, dict):
            raise EvidenceVerificationError("competing_explanations_review is required")
        _text(review.get("reviewer"), "competing_explanations_review.reviewer")
        _time(review.get("reviewed_at"), "competing_explanations_review.reviewed_at")
        alternatives = review.get("alternatives")
        if not isinstance(alternatives, list) or not alternatives:
            raise EvidenceVerificationError("at least one competing explanation must be assessed")
        ids = set()
        for item in alternatives:
            if not isinstance(item, dict):
                raise EvidenceVerificationError("each competing explanation must be an object")
            aid = _text(item.get("alternative_id"), "alternative_id")
            if aid in ids:
                raise EvidenceVerificationError("alternative IDs must be unique")
            ids.add(aid)
            _text(item.get("description"), "alternative.description")
            _text(item.get("assessment"), "alternative.assessment")
            if item.get("status") not in {"ASSESSED_NOT_EXCLUDED", "DISFAVORED", "UNRESOLVED"}:
                raise EvidenceVerificationError("alternative status is invalid")
        return all(x["status"] == "DISFAVORED" for x in alternatives)

    def adjudicate(self, *, execution_report, artifact_verification_records,
                   measurement_reviews, protocol_review, statistical_review,
                   reproducibility_review, competing_explanations_review, now=None):
        observations = self.validate_execution_report(execution_report)
        artifacts_ok, artifact_map = self._artifact_records(observations, artifact_verification_records)
        measurements_ok = self._measurement_reviews(observations, measurement_reviews)
        protocol_ok = self._protocol_review(execution_report, protocol_review)
        statistics_ok = self._statistical_review(statistical_review)
        reproducible = self._reproducibility_review(reproducibility_review)
        alternatives_ok = self._alternatives_review(competing_explanations_review)
        deviations = execution_report.get("protocol_deviations", [])
        unresolved = [d.get("deviation_id") for d in deviations
                      if d.get("resolution_status") not in {"RESOLVED", "ACCEPTED_WITH_RATIONALE"}]
        gates = {
            "all_source_artifacts_have_external_verification_attestation": artifacts_ok,
            "all_measurements_individually_verified": measurements_ok,
            "protocol_compliance_confirmed_and_deviations_resolved": protocol_ok,
            "statistical_analysis_reviewed": statistics_ok,
            "independent_reproduction_reported": reproducible,
            "competing_explanations_assessed_and_disfavored": alternatives_ok,
        }
        complete = all(gates.values())
        state = "VERIFIED_EVIDENCE_PENDING_ADJUDICATION" if complete else (
            "INCONCLUSIVE" if any(x.get("status") == "INCONCLUSIVE" for x in measurement_reviews)
            or protocol_review.get("status") == "INCONCLUSIVE"
            or reproducibility_review.get("status") == "INCONCLUSIVE"
            else "INCOMPLETE")
        timestamp = now or datetime.now(timezone.utc)
        if not isinstance(timestamp, datetime) or timestamp.tzinfo is None:
            raise EvidenceVerificationError("now must be timezone-aware")
        created = timestamp.astimezone(timezone.utc).isoformat()
        report = {
            "schema": "imia.autonomous-experimental-evidence-verification/1.0",
            "report_id": uuid.uuid4().hex,
            "created_at": created,
            "upstream": {"m38_execution_report_id": execution_report["report_id"],
                         "m38_execution_report_digest": _digest(execution_report)},
            "review_inputs": {"artifact_verification_record_count": len(artifact_map),
                              "measurement_review_count": len(measurement_reviews),
                              "protocol_review_status": protocol_review["status"],
                              "statistical_review_status": statistical_review["status"],
                              "reproducibility_status": reproducibility_review["status"],
                              "competing_explanation_count": len(competing_explanations_review["alternatives"])},
            "gates": gates,
            "unresolved_protocol_deviation_ids": unresolved,
            "adjudication": {"state": state,
                "recommendation": "SUBMIT_FOR_HUMAN_SCIENTIFIC_ADJUDICATION" if complete else "RETURN_FOR_EVIDENCE_COMPLETION_OR_REVIEW",
                "scientific_claim_accepted": False, "hypothesis_updated": False,
                "tect_x_transition_authorized": False},
            "limitations": [
                "Artifact verification records are external verifier attestations; this module does not fetch artifact bytes or recompute their content hashes.",
                "Measurement verification and ACTUAL origin are reviewer/submitter attestations, not instrument-level proof.",
                "Statistical review metadata and reported estimates are not independently recomputed from the dataset by this module.",
                "A reproduction status is recorded as a reviewer assertion; reproduction execution is not performed here.",
                "Disfavoring listed alternatives does not prove that all competing explanations have been identified or excluded.",
                "No SUPPORTED transition, scientific finding acceptance, or hypothesis update is performed."
            ]}
        return self._append(report)

    def _append(self, report):
        payload = _json(report)
        row = self.db.execute("SELECT record_hash FROM evidence_verification_reports ORDER BY seq DESC LIMIT 1").fetchone()
        previous = row[0] if row else GENESIS
        digest = hashlib.sha256((previous + payload).encode("utf-8")).hexdigest()
        self.db.execute("INSERT INTO evidence_verification_reports(report_id,report_json,previous_hash,record_hash,created_at) VALUES(?,?,?,?,?)",
                        (report["report_id"], payload, previous, digest, report["created_at"]))
        self.db.commit()
        report["ledger"] = {"previous_hash": previous, "record_hash": digest,
                            "integrity": "HASH_LINKED_APPEND_ONLY"}
        return report

    def verify_ledger(self):
        previous = GENESIS
        rows = self.db.execute("SELECT report_json,previous_hash,record_hash FROM evidence_verification_reports ORDER BY seq").fetchall()
        for payload, stored_previous, stored_hash in rows:
            if stored_previous != previous:
                return {"valid": False, "reason": "previous hash mismatch"}
            if hashlib.sha256((previous + payload).encode("utf-8")).hexdigest() != stored_hash:
                return {"valid": False, "reason": "record hash mismatch"}
            previous = stored_hash
        return {"valid": True, "records": len(rows), "final_hash": previous}
