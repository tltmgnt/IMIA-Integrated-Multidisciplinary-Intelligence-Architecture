"""Auditable monitoring and evidence intake for IMIA M38.

This module records supplied execution events and observation metadata. It does
not operate instruments, verify external artifacts, or accept scientific claims.
"""
import hashlib, json, math, re, sqlite3, uuid
from datetime import datetime, timezone


class ExecutionMonitoringError(ValueError):
    """Invalid execution-monitoring input."""


GENESIS = "0" * 64
EVENT_TYPES = {"EXECUTION_STARTED", "OBSERVATION_RECORDED", "PROTOCOL_DEVIATION",
               "INSTRUMENT_CALIBRATED", "EXECUTION_COMPLETED"}
HEX64 = re.compile(r"^[0-9a-f]{64}$")


def _json(value):
    try:
        return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)
    except (TypeError, ValueError):
        raise ExecutionMonitoringError("value must be finite JSON-compatible data")


def _digest(value):
    return hashlib.sha256(_json(value).encode()).hexdigest()


def _text(value, name):
    if not isinstance(value, str) or not value.strip():
        raise ExecutionMonitoringError(name + " must be non-empty text")
    return value.strip()


def _time(value, name):
    if not isinstance(value, str):
        raise ExecutionMonitoringError(name + " must be an ISO-8601 timestamp")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        raise ExecutionMonitoringError(name + " must be an ISO-8601 timestamp")
    if parsed.tzinfo is None:
        raise ExecutionMonitoringError(name + " must include a timezone")
    return parsed.astimezone(timezone.utc).isoformat()


def _validate_observation_value(value):
    _json(value)
    if isinstance(value, dict) and value.get("origin") in {"SIMULATED", "SYNTHETIC"}:
        raise ExecutionMonitoringError("simulated or synthetic values cannot be ingested as observations")


class ExperimentalExecutionMonitor:
    """Register protocol execution evidence without promoting it to findings."""

    def __init__(self, path=":memory:"):
        self.db = sqlite3.connect(path)
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS execution_monitoring_reports (
          seq INTEGER PRIMARY KEY AUTOINCREMENT, report_id TEXT UNIQUE NOT NULL,
          report_json TEXT NOT NULL, previous_hash TEXT NOT NULL,
          record_hash TEXT NOT NULL, created_at TEXT NOT NULL
        );
        CREATE TRIGGER IF NOT EXISTS execution_reports_no_update
        BEFORE UPDATE ON execution_monitoring_reports
        BEGIN SELECT RAISE(ABORT, 'append-only execution ledger'); END;
        CREATE TRIGGER IF NOT EXISTS execution_reports_no_delete
        BEFORE DELETE ON execution_monitoring_reports
        BEGIN SELECT RAISE(ABORT, 'append-only execution ledger'); END;
        """)
        self.db.commit()

    @staticmethod
    def validate_m37_plan(plan):
        if not isinstance(plan, dict) or plan.get("schema") != "imia.autonomous-experimental-design/1.0":
            raise ExecutionMonitoringError("valid M37 experimental-design report required")
        if plan.get("execution", {}).get("state") != "PROPOSED_NOT_EXECUTED":
            raise ExecutionMonitoringError("M37 plan must remain a proposal; create a new execution record")
        if plan.get("selection", {}).get("selected_design_id") is None:
            raise ExecutionMonitoringError("M37 design must be explicitly selected before execution")
        selected = plan["selection"]["selected_design_id"]
        design = next((x for x in plan.get("candidate_designs", [])
                       if x.get("eligible") and x.get("design_id") == selected), None)
        if design is None:
            raise ExecutionMonitoringError("selected design must be an eligible M37 candidate")
        return selected, design

    @staticmethod
    def _validate_authorization(authorization):
        if not isinstance(authorization, dict):
            raise ExecutionMonitoringError("execution authorization record is required")
        for key in ("authorization_id", "authorized_by", "scope", "approved_at"):
            _text(authorization.get(key), "authorization." + key)
        _time(authorization["approved_at"], "authorization.approved_at")
        if authorization.get("status") != "APPROVED":
            raise ExecutionMonitoringError("authorization status must be APPROVED")
        if authorization.get("ethics_review_status") not in {"APPROVED", "NOT_APPLICABLE_DOCUMENTED"}:
            raise ExecutionMonitoringError("documented ethics review approval is required")
        return authorization

    @staticmethod
    def _validate_event(event, selected_design_id):
        if not isinstance(event, dict):
            raise ExecutionMonitoringError("each event must be an object")
        kind = event.get("event_type")
        if kind not in EVENT_TYPES:
            raise ExecutionMonitoringError("unsupported execution event type")
        event_id = _text(event.get("event_id"), "event_id")
        recorded_by = _text(event.get("recorded_by"), "recorded_by")
        occurred_at = _time(event.get("occurred_at"), "occurred_at")
        payload = event.get("payload", {})
        if not isinstance(payload, dict):
            raise ExecutionMonitoringError("event payload must be an object")
        result = {"event_id": event_id, "event_type": kind, "recorded_by": recorded_by,
                  "occurred_at": occurred_at, "payload": payload}
        if kind == "OBSERVATION_RECORDED":
            if event.get("origin") != "ACTUAL":
                raise ExecutionMonitoringError("only explicitly ACTUAL-origin records can be submitted as observations")
            _text(event.get("measurement_id"), "measurement_id")
            _text(event.get("unit"), "unit")
            value = event.get("value")
            _validate_observation_value(value)
            artifact_digest = event.get("source_artifact_sha256")
            if not isinstance(artifact_digest, str) or not HEX64.fullmatch(artifact_digest):
                raise ExecutionMonitoringError("observation requires a 64-character source artifact SHA-256")
            result["observation"] = {"measurement_id": event["measurement_id"],
                "value": value, "unit": event["unit"], "origin": "ACTUAL",
                "source_artifact_sha256": artifact_digest,
                "source_artifact_ref": _text(event.get("source_artifact_ref"), "source_artifact_ref"),
                "evidence_status": "PENDING_SOURCE_AND_MEASUREMENT_VERIFICATION"}
        elif kind == "PROTOCOL_DEVIATION":
            result["deviation"] = {"deviation_id": _text(payload.get("deviation_id"), "deviation_id"),
                "description": _text(payload.get("description"), "deviation.description"),
                "impact_assessment": payload.get("impact_assessment", "NOT_ASSESSED"),
                "resolution_status": payload.get("resolution_status", "OPEN")}
        elif kind == "INSTRUMENT_CALIBRATED":
            result["calibration"] = {"instrument_id": _text(payload.get("instrument_id"), "instrument_id"),
                "certificate_ref": _text(payload.get("certificate_ref"), "certificate_ref"),
                "calibrated_at": _time(payload.get("calibrated_at"), "calibrated_at"),
                "valid_until": _time(payload.get("valid_until"), "valid_until")}
        elif kind == "EXECUTION_STARTED":
            result["start"] = {"site": _text(payload.get("site"), "start.site"),
                "protocol_version": _text(payload.get("protocol_version"), "start.protocol_version")}
        elif kind == "EXECUTION_COMPLETED":
            result["completion"] = {"completion_note": _text(payload.get("completion_note"), "completion_note")}
        return result

    def monitor(self, *, campaign_id, m37_plan, authorization, events, now=None):
        campaign_id = _text(campaign_id, "campaign_id")
        selected_id, selected = self.validate_m37_plan(m37_plan)
        authorization = self._validate_authorization(authorization)
        if not isinstance(events, list) or not events:
            raise ExecutionMonitoringError("at least one execution event is required")
        normalized = [self._validate_event(e, selected_id) for e in events]
        ids = [e["event_id"] for e in normalized]
        if len(set(ids)) != len(ids):
            raise ExecutionMonitoringError("event IDs must be unique")
        normalized.sort(key=lambda e: e["occurred_at"])
        kinds = [e["event_type"] for e in normalized]
        if kinds.count("EXECUTION_STARTED") != 1:
            raise ExecutionMonitoringError("exactly one EXECUTION_STARTED event is required")
        if kinds.count("EXECUTION_COMPLETED") > 1:
            raise ExecutionMonitoringError("at most one EXECUTION_COMPLETED event is permitted")
        start_index = kinds.index("EXECUTION_STARTED")
        if any(k in {"OBSERVATION_RECORDED", "PROTOCOL_DEVIATION", "INSTRUMENT_CALIBRATED"}
               for k in kinds[:start_index]):
            raise ExecutionMonitoringError("execution evidence cannot precede execution start")
        if "EXECUTION_COMPLETED" in kinds and kinds.index("EXECUTION_COMPLETED") != len(kinds) - 1:
            raise ExecutionMonitoringError("completion must be the final event")
        if "EXECUTION_COMPLETED" in kinds and not any(k == "OBSERVATION_RECORDED" for k in kinds):
            raise ExecutionMonitoringError("completion requires at least one submitted observation")
        timestamp = now or datetime.now(timezone.utc)
        if not isinstance(timestamp, datetime) or timestamp.tzinfo is None:
            raise ExecutionMonitoringError("now must be timezone-aware")
        created = timestamp.astimezone(timezone.utc).isoformat()
        observations = [e["observation"] for e in normalized if "observation" in e]
        deviations = [e["deviation"] for e in normalized if "deviation" in e]
        calibrations = [e["calibration"] for e in normalized if "calibration" in e]
        completed = "EXECUTION_COMPLETED" in kinds
        report = {"schema": "imia.experimental-execution-monitoring/1.0",
            "report_id": uuid.uuid4().hex, "campaign_id": campaign_id, "created_at": created,
            "upstream": {"m37_plan_report_id": _text(m37_plan.get("report_id"), "m37_plan.report_id"),
                         "m37_plan_digest": _digest(m37_plan), "selected_design_id": selected_id,
                         "selected_design_digest": _digest(selected)},
            "authorization": authorization,
            "events": normalized, "observations": observations, "protocol_deviations": deviations,
            "instrument_calibrations": calibrations,
            "execution": {"state": "COMPLETED_PENDING_REVIEW" if completed else "IN_PROGRESS",
                "started": True, "completed": completed, "observation_count": len(observations),
                "deviation_count": len(deviations)},
            "evidence_governance": {"source_artifacts_verified": False,
                "measurements_independently_validated": False, "protocol_compliance_adjudicated": False,
                "scientific_findings_accepted": False, "causal_claim_accepted": False,
                "hypothesis_updated": False,
                "status": "RAW_EXECUTION_EVIDENCE_PENDING_VERIFICATION"},
            "limitations": ["Artifact references and digests are recorded, not independently fetched or verified.",
                "ACTUAL origin is an attestation supplied by the submitter, not proof of measurement authenticity.",
                "No statistical analysis, causal identification, or scientific conclusion is performed."]}
        return self._append(report)

    def _append(self, report):
        payload = _json(report)
        row = self.db.execute("SELECT record_hash FROM execution_monitoring_reports ORDER BY seq DESC LIMIT 1").fetchone()
        previous = row[0] if row else GENESIS
        digest = hashlib.sha256((previous + payload).encode()).hexdigest()
        self.db.execute("INSERT INTO execution_monitoring_reports(report_id,report_json,previous_hash,record_hash,created_at) VALUES(?,?,?,?,?)",
                        (report["report_id"], payload, previous, digest, report["created_at"]))
        self.db.commit()
        report["ledger"] = {"previous_hash": previous, "record_hash": digest, "integrity": "HASH_LINKED_APPEND_ONLY"}
        return report

    def verify_ledger(self):
        previous = GENESIS
        rows = self.db.execute("SELECT report_json,previous_hash,record_hash FROM execution_monitoring_reports ORDER BY seq").fetchall()
        for payload, stored_previous, stored_hash in rows:
            if stored_previous != previous:
                return {"valid": False, "reason": "previous hash mismatch"}
            if hashlib.sha256((previous + payload).encode()).hexdigest() != stored_hash:
                return {"valid": False, "reason": "record hash mismatch"}
            previous = stored_hash
        return {"valid": True, "records": len(rows), "final_hash": previous}
