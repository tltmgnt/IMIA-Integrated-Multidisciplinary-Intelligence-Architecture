"""Evidence-weighted hypothesis updates and temporal revalidation events.

Weights summarize declared evidence metadata; they are not probabilities,
scientific truth scores, or substitutes for independent scientific review.
Revalidation is submitted only through an explicitly supplied authorized
workflow callback. This module never mutates TemporalRegistry directly.
"""
import hashlib
import json
import sqlite3
import uuid
from datetime import datetime, timezone

from .integration_acceptance import digest


class HypothesisEvidenceError(ValueError):
    """Invalid evidence record, assessment, or governance receipt."""


OUTCOMES = {"SUPPORTS", "CONTRADICTS", "INCONCLUSIVE", "STALE", "MISSING"}


class EvidenceWeightedRevalidation:
    GENESIS = "0" * 64

    def __init__(self, path=":memory:"):
        self.db = sqlite3.connect(path)
        self.db.execute("""CREATE TABLE IF NOT EXISTS hypothesis_evidence (
            evidence_id TEXT PRIMARY KEY, claim_id TEXT NOT NULL,
            hypothesis_id TEXT NOT NULL, outcome TEXT NOT NULL,
            quality REAL NOT NULL, independence REAL NOT NULL,
            source_ref TEXT NOT NULL, source_digest TEXT NOT NULL,
            recorded_at TEXT NOT NULL, metadata_json TEXT NOT NULL)""")
        self.db.execute("""CREATE TABLE IF NOT EXISTS hypothesis_assessments (
            assessment_id TEXT PRIMARY KEY, claim_id TEXT NOT NULL,
            hypothesis_id TEXT NOT NULL, assessment_json TEXT NOT NULL,
            previous_hash TEXT NOT NULL, record_hash TEXT NOT NULL,
            created_at TEXT NOT NULL)""")
        self.db.execute("""CREATE TABLE IF NOT EXISTS revalidation_submissions (
            submission_id TEXT PRIMARY KEY, event_digest TEXT NOT NULL,
            receipt_json TEXT NOT NULL, created_at TEXT NOT NULL)""")
        self.db.executescript("""
        CREATE TRIGGER IF NOT EXISTS hypothesis_evidence_no_update
        BEFORE UPDATE ON hypothesis_evidence BEGIN
            SELECT RAISE(ABORT, 'hypothesis evidence is append-only');
        END;
        CREATE TRIGGER IF NOT EXISTS hypothesis_evidence_no_delete
        BEFORE DELETE ON hypothesis_evidence BEGIN
            SELECT RAISE(ABORT, 'hypothesis evidence is append-only');
        END;
        CREATE TRIGGER IF NOT EXISTS hypothesis_assessments_no_update
        BEFORE UPDATE ON hypothesis_assessments BEGIN
            SELECT RAISE(ABORT, 'hypothesis assessments are append-only');
        END;
        CREATE TRIGGER IF NOT EXISTS hypothesis_assessments_no_delete
        BEFORE DELETE ON hypothesis_assessments BEGIN
            SELECT RAISE(ABORT, 'hypothesis assessments are append-only');
        END;
        CREATE TRIGGER IF NOT EXISTS revalidation_submissions_no_update
        BEFORE UPDATE ON revalidation_submissions BEGIN
            SELECT RAISE(ABORT, 'revalidation submissions are append-only');
        END;
        CREATE TRIGGER IF NOT EXISTS revalidation_submissions_no_delete
        BEFORE DELETE ON revalidation_submissions BEGIN
            SELECT RAISE(ABORT, 'revalidation submissions are append-only');
        END;
        """)
        self.db.commit()

    @staticmethod
    def _canonical(value):
        try:
            return json.dumps(value, sort_keys=True, separators=(",", ":"),
                              allow_nan=False)
        except (TypeError, ValueError):
            raise HypothesisEvidenceError("values must be finite JSON data")

    @staticmethod
    def _text(value, field):
        if not isinstance(value, str) or not value.strip():
            raise HypothesisEvidenceError(field + " must be non-empty text")
        return value.strip()

    @staticmethod
    def _unit(value, field):
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise HypothesisEvidenceError(field + " must be numeric")
        if not 0.0 <= float(value) <= 1.0:
            raise HypothesisEvidenceError(field + " must be between 0 and 1")
        return float(value)

    @staticmethod
    def _record_hash(record):
        raw = json.dumps(record, sort_keys=True, separators=(",", ":"),
                         allow_nan=False).encode("utf-8")
        return hashlib.sha256(raw).hexdigest()

    def add_evidence(self, *, evidence_id, claim_id, hypothesis_id, outcome,
                     quality, independence, source_ref, source_digest,
                     recorded_at=None, metadata=None):
        evidence_id = self._text(evidence_id, "evidence_id")
        claim_id = self._text(claim_id, "claim_id")
        hypothesis_id = self._text(hypothesis_id, "hypothesis_id")
        source_ref = self._text(source_ref, "source_ref")
        if outcome not in OUTCOMES:
            raise HypothesisEvidenceError("unsupported evidence outcome")
        if not isinstance(source_digest, str) or len(source_digest) != 64 or any(
            c not in "0123456789abcdef" for c in source_digest):
            raise HypothesisEvidenceError("source_digest must be a lowercase SHA-256 hex digest")
        quality = self._unit(quality, "quality")
        independence = self._unit(independence, "independence")
        timestamp = recorded_at or datetime.now(timezone.utc)
        if not isinstance(timestamp, datetime) or timestamp.tzinfo is None:
            raise HypothesisEvidenceError("recorded_at must be timezone-aware")
        metadata = metadata or {}
        if not isinstance(metadata, dict):
            raise HypothesisEvidenceError("metadata must be an object")
        encoded = self._canonical(metadata)
        created = timestamp.astimezone(timezone.utc).isoformat()
        with self.db:
            self.db.execute("""INSERT INTO hypothesis_evidence
                VALUES(?,?,?,?,?,?,?,?,?,?)""",
                (evidence_id, claim_id, hypothesis_id, outcome, quality,
                 independence, source_ref, source_digest, created, encoded))
        return {"evidence_id": evidence_id, "claim_id": claim_id,
                "hypothesis_id": hypothesis_id, "outcome": outcome,
                "source_digest": source_digest, "recorded_at": created}

    def evidence_history(self, claim_id, hypothesis_id):
        rows = self.db.execute("""SELECT evidence_id,outcome,quality,independence,
            source_ref,source_digest,recorded_at,metadata_json
            FROM hypothesis_evidence WHERE claim_id=? AND hypothesis_id=?
            ORDER BY recorded_at,evidence_id""", (claim_id, hypothesis_id))
        return [{"evidence_id": a, "outcome": b, "quality": c,
                 "independence": d, "source_ref": e, "source_digest": f,
                 "recorded_at": g, "metadata": json.loads(h)}
                for a,b,c,d,e,f,g,h in rows]

    def _head(self):
        row = self.db.execute("""SELECT record_hash FROM hypothesis_assessments
            ORDER BY rowid DESC LIMIT 1""").fetchone()
        return row[0] if row else self.GENESIS

    def assess(self, *, claim_id, hypothesis_id, temporal_node_id=None,
               now=None, stale_after_days=None, support_threshold=0.7,
               contradiction_threshold=0.3):
        claim_id = self._text(claim_id, "claim_id")
        hypothesis_id = self._text(hypothesis_id, "hypothesis_id")
        support_threshold = self._unit(support_threshold, "support_threshold")
        contradiction_threshold = self._unit(contradiction_threshold, "contradiction_threshold")
        if stale_after_days is not None and (
            isinstance(stale_after_days, bool) or not isinstance(stale_after_days, int)
            or stale_after_days < 0):
            raise HypothesisEvidenceError("stale_after_days must be a non-negative integer")
        timestamp = now or datetime.now(timezone.utc)
        if not isinstance(timestamp, datetime) or timestamp.tzinfo is None:
            raise HypothesisEvidenceError("now must be timezone-aware")
        current = timestamp.astimezone(timezone.utc)
        records = self.evidence_history(claim_id, hypothesis_id)
        assessed = []
        for item in records:
            age_days = max(0.0, (current - datetime.fromisoformat(
                item["recorded_at"])).total_seconds() / 86400.0)
            outcome = item["outcome"]
            if stale_after_days is not None and age_days > stale_after_days:
                outcome = "STALE"
            weight = item["quality"] * item["independence"]
            assessed.append({**item, "effective_weight": weight,
                             "age_days": age_days, "effective_outcome": outcome})
        support = sum(x["effective_weight"] for x in assessed
                      if x["effective_outcome"] == "SUPPORTS")
        contradict = sum(x["effective_weight"] for x in assessed
                         if x["effective_outcome"] == "CONTRADICTS")
        inconclusive = sum(x["effective_weight"] for x in assessed
                           if x["effective_outcome"] == "INCONCLUSIVE")
        stale = sum(x["effective_weight"] for x in assessed
                    if x["effective_outcome"] == "STALE")
        missing = sum(x["effective_weight"] for x in assessed
                      if x["effective_outcome"] == "MISSING")
        total = support + contradict
        balance = support / total if total else None
        if not assessed:
            state = "NO_EVIDENCE"
        elif stale or missing:
            state = "REVALIDATION_REQUIRED_STALE_OR_MISSING_EVIDENCE"
        elif balance is not None and balance >= support_threshold:
            state = "SUPPORT_WEIGHT_PREDOMINANT"
        elif balance is not None and balance <= contradiction_threshold:
            state = "CONTRADICTION_WEIGHT_PREDOMINANT"
        elif total == 0:
            state = "INSUFFICIENT_DIRECTIONAL_EVIDENCE"
        else:
            state = "MIXED_OR_UNRESOLVED_EVIDENCE"
        recommended = state in {
            "NO_EVIDENCE", "REVALIDATION_REQUIRED_STALE_OR_MISSING_EVIDENCE",
            "CONTRADICTION_WEIGHT_PREDOMINANT", "MIXED_OR_UNRESOLVED_EVIDENCE",
        }
        created = current.isoformat()
        assessment_id = str(uuid.uuid4())
        event = None
        if recommended:
            event = {
                "schema": "imia.temporal-revalidation-event/1.0",
                "event_id": str(uuid.uuid4()),
                "claim_id": claim_id,
                "hypothesis_id": hypothesis_id,
                "temporal_node_id": temporal_node_id,
                "assessment_id": assessment_id,
                "trigger": state,
                "evidence_ids": [x["evidence_id"] for x in assessed],
                "evidence_digest": digest(assessed),
                "requested_action": "REVIEW_AND_REASSESS_CURRENT_CLAIM_VERSION",
                "automatic_invalidation": False,
                "scientific_validity_established": False,
                "created_at": created,
            }
        report = {
            "schema": "imia.hypothesis-evidence-assessment/1.0",
            "assessment_id": assessment_id, "claim_id": claim_id,
            "hypothesis_id": hypothesis_id, "assessed_at": created,
            "evidence_count": len(assessed),
            "weights": {"support": support, "contradict": contradict,
                        "inconclusive": inconclusive, "stale": stale,
                        "missing": missing, "directional_balance": balance},
            "state": state, "revalidation_recommended": recommended,
            "evidence": assessed, "revalidation_event": event,
            "epistemic_limits": [
                "Quality and independence weights are declared metadata, not calibrated probabilities.",
                "Directional balance is not a posterior probability or scientific truth score.",
                "Evidence records are not automatically independent merely because their IDs differ.",
                "A stale or missing evidence flag triggers review; it does not prove a claim false.",
                "This assessment does not approve, reject, or invalidate a scientific claim.",
            ],
        }
        self._canonical(report)
        record = {"assessment_id": assessment_id, "claim_id": claim_id,
                  "hypothesis_id": hypothesis_id, "assessment_json": self._canonical(report),
                  "previous_hash": self._head(), "created_at": created}
        record_hash = self._record_hash(record)
        with self.db:
            self.db.execute("""INSERT INTO hypothesis_assessments
                VALUES(?,?,?,?,?,?,?)""",
                (assessment_id, claim_id, hypothesis_id, record["assessment_json"],
                 record["previous_hash"], record_hash, created))
        return {**report, "ledger_record_hash": record_hash}

    def submit_revalidation(self, event, authorized_submitter):
        """Submit through an explicitly supplied governance workflow adapter.

        Adapter contract: callback(event) -> {"status":"ACCEPTED",
        "event_id": <same event id>, "receipt": <JSON object>}.
        """
        if not isinstance(event, dict) or event.get("schema") != "imia.temporal-revalidation-event/1.0":
            raise HypothesisEvidenceError("valid temporal revalidation event required")
        if not callable(authorized_submitter):
            raise HypothesisEvidenceError("authorized governance submitter callback required")
        response = authorized_submitter(event)
        if not isinstance(response, dict) or response.get("status") != "ACCEPTED":
            raise HypothesisEvidenceError("governance workflow did not accept revalidation event")
        if response.get("event_id") != event.get("event_id"):
            raise HypothesisEvidenceError("governance receipt event_id mismatch")
        receipt = response.get("receipt")
        if not isinstance(receipt, dict) or not receipt:
            raise HypothesisEvidenceError("governance workflow must return a receipt")
        encoded = self._canonical(response)
        submission_id = str(uuid.uuid4())
        created = datetime.now(timezone.utc).isoformat()
        with self.db:
            self.db.execute("""INSERT INTO revalidation_submissions
                VALUES(?,?,?,?)""",
                (submission_id, digest(event), encoded, created))
        return {"submission_id": submission_id, "event_id": event["event_id"],
                "status": "ACCEPTED", "receipt": receipt}

    def verify_assessment_ledger(self):
        previous, checked = self.GENESIS, 0
        rows = self.db.execute("""SELECT assessment_id,claim_id,hypothesis_id,
            assessment_json,previous_hash,record_hash,created_at
            FROM hypothesis_assessments ORDER BY rowid""")
        for row in rows:
            record = {"assessment_id": row[0], "claim_id": row[1],
                      "hypothesis_id": row[2], "assessment_json": row[3],
                      "previous_hash": row[4], "created_at": row[6]}
            if row[4] != previous or self._record_hash(record) != row[5]:
                return {"valid": False, "records_checked": checked,
                        "failed_assessment": row[0]}
            previous, checked = row[5], checked + 1
        return {"valid": True, "records_checked": checked, "head_hash": previous}

    def close(self):
        self.db.close()
