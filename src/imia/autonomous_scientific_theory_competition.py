"""M44: theory-derived predictions and discriminating experiment design.

Predictions and experiment plans are proposals, not observations. This module
does not execute experiments or infer scientific truth from supplied outcomes.
"""
import hashlib
import json
import re
import sqlite3
import uuid
from datetime import datetime, timezone

HEX64 = re.compile(r"^[0-9a-f]{64}$")
GENESIS = "0" * 64


class TheoryCompetitionError(ValueError):
    """Invalid prediction, experiment plan, or recorded outcome."""


def _json(value):
    try:
        return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)
    except (TypeError, ValueError):
        raise TheoryCompetitionError("finite JSON-compatible values required")


def _required(value, field):
    if not isinstance(value, str) or not value.strip():
        raise TheoryCompetitionError(field + " must be non-empty text")
    return value.strip()


def _timestamp(value, field):
    _required(value, field)
    try:
        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        raise TheoryCompetitionError(field + " must be timezone-aware ISO-8601")
    if dt.tzinfo is None:
        raise TheoryCompetitionError(field + " must include timezone")
    return dt.astimezone(timezone.utc).isoformat()


def _digest(value, field):
    if not isinstance(value, str) or not HEX64.fullmatch(value):
        raise TheoryCompetitionError(field + " must be lowercase SHA-256")
    return value


class AutonomousScientificTheoryCompetition:
    """Version-bound prediction registry, discrimination planner and outcome log."""

    def __init__(self, path=":memory:"):
        self.db = sqlite3.connect(path)
        self.db.execute("PRAGMA foreign_keys=ON")
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS predictions(
          prediction_id TEXT PRIMARY KEY, payload TEXT NOT NULL, digest TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS experiments(
          experiment_id TEXT PRIMARY KEY, payload TEXT NOT NULL, digest TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS outcomes(
          outcome_id TEXT PRIMARY KEY, payload TEXT NOT NULL, digest TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS events(
          seq INTEGER PRIMARY KEY AUTOINCREMENT, payload TEXT NOT NULL,
          previous_hash TEXT NOT NULL, record_hash TEXT NOT NULL);
        CREATE TRIGGER IF NOT EXISTS predictions_no_update BEFORE UPDATE ON predictions
          BEGIN SELECT RAISE(ABORT,'predictions are immutable'); END;
        CREATE TRIGGER IF NOT EXISTS predictions_no_delete BEFORE DELETE ON predictions
          BEGIN SELECT RAISE(ABORT,'predictions are immutable'); END;
        CREATE TRIGGER IF NOT EXISTS experiments_no_update BEFORE UPDATE ON experiments
          BEGIN SELECT RAISE(ABORT,'experiment plans are immutable'); END;
        CREATE TRIGGER IF NOT EXISTS experiments_no_delete BEFORE DELETE ON experiments
          BEGIN SELECT RAISE(ABORT,'experiment plans are immutable'); END;
        CREATE TRIGGER IF NOT EXISTS outcomes_no_update BEFORE UPDATE ON outcomes
          BEGIN SELECT RAISE(ABORT,'observed outcomes are immutable'); END;
        CREATE TRIGGER IF NOT EXISTS outcomes_no_delete BEFORE DELETE ON outcomes
          BEGIN SELECT RAISE(ABORT,'observed outcomes are immutable'); END;
        CREATE TRIGGER IF NOT EXISTS events_no_update BEFORE UPDATE ON events
          BEGIN SELECT RAISE(ABORT,'event history is append-only'); END;
        CREATE TRIGGER IF NOT EXISTS events_no_delete BEFORE DELETE ON events
          BEGIN SELECT RAISE(ABORT,'event history is append-only'); END;
        """)
        self.db.commit()

    def _event(self, event):
        payload = _json(event)
        row = self.db.execute("SELECT record_hash FROM events ORDER BY seq DESC LIMIT 1").fetchone()
        previous = row[0] if row else GENESIS
        digest = hashlib.sha256((previous + payload).encode()).hexdigest()
        self.db.execute("INSERT INTO events(payload,previous_hash,record_hash) VALUES(?,?,?)",
                        (payload, previous, digest))
        return digest

    def _get(self, table, key, value):
        if table not in {"predictions", "experiments", "outcomes"}:
            raise TheoryCompetitionError("unsupported record type")
        row = self.db.execute("SELECT payload,digest FROM " + table + " WHERE " +
                              ("prediction_id" if table == "predictions" else
                               "experiment_id" if table == "experiments" else "outcome_id") +
                              "=?", (value,)).fetchone()
        if not row:
            raise TheoryCompetitionError("unknown " + key)
        return json.loads(row[0]), row[1]

    def _m43_evaluation(self, engine, evaluation_id):
        try:
            record, digest = engine._get("evaluations", "evaluation_id",
                                         _required(evaluation_id, "source_evaluation_id"))
        except Exception as exc:
            raise TheoryCompetitionError("registered M43 evaluation required") from exc
        if record.get("schema") != "imia.theory-evaluation/1.0":
            raise TheoryCompetitionError("M43 theory-evaluation/1.0 required")
        return record, digest

    def register_prediction(self, *, m43_engine, theory_id, revision, source_evaluation_id,
                            prediction_id, observable, conditions, method, predicted_outcomes,
                            falsification_criterion, assumptions, provenance, predicted_at):
        evaluation, evaluation_digest = self._m43_evaluation(m43_engine, source_evaluation_id)
        if evaluation.get("theory_id") != theory_id or evaluation.get("revision") != revision:
            raise TheoryCompetitionError("source evaluation must bind exact theory revision")
        if not isinstance(predicted_outcomes, list) or len(predicted_outcomes) < 1:
            raise TheoryCompetitionError("at least one predicted outcome required")
        outcomes = sorted(set(_required(x, "predicted outcome") for x in predicted_outcomes))
        if not isinstance(assumptions, list):
            raise TheoryCompetitionError("assumptions must be a list")
        record = {
            "schema": "imia.theory-prediction/1.0",
            "prediction_id": _required(prediction_id, "prediction_id"),
            "theory_id": _required(theory_id, "theory_id"),
            "revision": _required(revision, "revision"),
            "source_evaluation_id": source_evaluation_id,
            "source_evaluation_digest": evaluation_digest,
            "observable": _required(observable, "observable"),
            "conditions": _required(conditions, "conditions"),
            "method": _required(method, "method"),
            "predicted_outcomes": outcomes,
            "falsification_criterion": _required(falsification_criterion, "falsification_criterion"),
            "assumptions": [_required(x, "assumption") for x in assumptions],
            "provenance": _required(provenance, "provenance"),
            "predicted_at": _timestamp(predicted_at, "predicted_at"),
            "status": "PREDICTION_NOT_OBSERVATION",
        }
        payload = _json(record)
        digest = hashlib.sha256(payload.encode()).hexdigest()
        with self.db:
            old = self.db.execute("SELECT digest FROM predictions WHERE prediction_id=?",
                                  (record["prediction_id"],)).fetchone()
            if old:
                raise TheoryCompetitionError("prediction_id already exists")
            self.db.execute("INSERT INTO predictions VALUES(?,?,?)",
                            (record["prediction_id"], payload, digest))
            self._event({"type": "PREDICTION_REGISTERED", "prediction_id": record["prediction_id"],
                         "digest": digest, "evaluation_digest": evaluation_digest})
        return {**record, "digest": digest}

    def design_discriminating_experiment(self, *, prediction_ids, experiment_id, question,
                                         protocol, controls, measurable_endpoint, safety_constraints,
                                         design_rationale, designer, designed_at):
        if not isinstance(prediction_ids, list) or len(prediction_ids) < 2:
            raise TheoryCompetitionError("at least two predictions required")
        if len(set(prediction_ids)) != len(prediction_ids):
            raise TheoryCompetitionError("prediction IDs must be distinct")
        predictions = []
        for pid in prediction_ids:
            p, d = self._get("predictions", "prediction_id", _required(pid, "prediction_id"))
            predictions.append((p, d))
        first = predictions[0][0]
        # Compare only predictions addressing the same operational question.
        for p, _ in predictions[1:]:
            if (p["observable"], p["conditions"]) != (first["observable"], first["conditions"]):
                raise TheoryCompetitionError("predictions must share observable and conditions")
        if len({p["theory_id"] for p, _ in predictions}) != len(predictions):
            raise TheoryCompetitionError("one prediction per distinct theory is required")
        pairwise = []
        for i, (a, _) in enumerate(predictions):
            for b, _ in predictions[i + 1:]:
                aset, bset = set(a["predicted_outcomes"]), set(b["predicted_outcomes"])
                pairwise.append({
                    "theory_a": a["theory_id"], "theory_b": b["theory_id"],
                    "overlap": sorted(aset & bset),
                    "distinguishable_outcomes_a": sorted(aset - bset),
                    "distinguishable_outcomes_b": sorted(bset - aset),
                    "discriminating": bool(aset - bset or bset - aset),
                })
        discriminating_pairs = sum(1 for p in pairwise if p["discriminating"])
        total_pairs = len(pairwise)
        record = {
            "schema": "imia.discriminating-experiment-plan/1.0",
            "experiment_id": _required(experiment_id, "experiment_id"),
            "question": _required(question, "question"),
            "observable": first["observable"],
            "conditions": first["conditions"],
            "protocol": _required(protocol, "protocol"),
            "controls": [_required(x, "control") for x in controls] if isinstance(controls, list)
                        else self._invalid_list("controls"),
            "measurable_endpoint": _required(measurable_endpoint, "measurable_endpoint"),
            "safety_constraints": [_required(x, "safety constraint") for x in safety_constraints]
                                  if isinstance(safety_constraints, list)
                                  else self._invalid_list("safety_constraints"),
            "design_rationale": _required(design_rationale, "design_rationale"),
            "designer": _required(designer, "designer"),
            "designed_at": _timestamp(designed_at, "designed_at"),
            "prediction_refs": [{"prediction_id": p["prediction_id"], "digest": d,
                                 "theory_id": p["theory_id"], "revision": p["revision"],
                                 "predicted_outcomes": p["predicted_outcomes"]}
                                for p, d in predictions],
            "pairwise_discrimination": pairwise,
            "discriminating_pair_count": discriminating_pairs,
            "total_pair_count": total_pairs,
            "design_assessment": "DISCRIMINATING" if discriminating_pairs else "NOT_DISCRIMINATING_ON_DECLARED_OUTCOMES",
            "status": "PROPOSED_NOT_EXECUTED",
            "limitations": ["Predicted outcomes and conditions are caller-supplied.",
                            "No power analysis, cost optimization, safety review, or execution is performed.",
                            "Disjoint declared outcomes do not guarantee empirical distinguishability."],
        }
        payload = _json(record)
        digest = hashlib.sha256(payload.encode()).hexdigest()
        with self.db:
            if self.db.execute("SELECT 1 FROM experiments WHERE experiment_id=?",
                               (record["experiment_id"],)).fetchone():
                raise TheoryCompetitionError("experiment_id already exists")
            self.db.execute("INSERT INTO experiments VALUES(?,?,?)",
                            (record["experiment_id"], payload, digest))
            self._event({"type": "EXPERIMENT_PLAN_REGISTERED", "experiment_id": record["experiment_id"],
                         "digest": digest, "design_assessment": record["design_assessment"]})
        return {**record, "digest": digest}

    @staticmethod
    def _invalid_list(name):
        raise TheoryCompetitionError(name + " must be a list")

    def record_observed_outcome(self, *, experiment_id, outcome_id, observed_outcome,
                                evidence_refs, deviations, observer, observed_at,
                                execution_record_ref, verification_status):
        experiment, experiment_digest = self._get("experiments", "experiment_id", experiment_id)
        if not isinstance(evidence_refs, list) or not evidence_refs:
            raise TheoryCompetitionError("evidence_refs required to record an outcome")
        refs = []
        for ref in evidence_refs:
            if not isinstance(ref, dict):
                raise TheoryCompetitionError("evidence reference must be an object")
            refs.append({
                "evidence_id": _required(ref.get("evidence_id"), "evidence_id"),
                "evidence_digest": _digest(ref.get("evidence_digest"), "evidence_digest"),
                "verification_status": ref.get("verification_status")
                    if ref.get("verification_status") in {"VERIFIED", "UNVERIFIED", "DISPUTED"}
                    else self._invalid_status(),
                "source_ref": _required(ref.get("source_ref"), "source_ref"),
            })
        if not isinstance(deviations, list):
            raise TheoryCompetitionError("deviations must be a list")
        record = {
            "schema": "imia.experimental-outcome/1.0",
            "outcome_id": _required(outcome_id, "outcome_id"),
            "experiment_id": experiment_id,
            "experiment_digest": experiment_digest,
            "observed_outcome": _required(observed_outcome, "observed_outcome"),
            "evidence_refs": refs,
            "deviations": [_required(x, "deviation") for x in deviations],
            "observer": _required(observer, "observer"),
            "observed_at": _timestamp(observed_at, "observed_at"),
            "execution_record_ref": _required(execution_record_ref, "execution_record_ref"),
            "verification_status": verification_status if verification_status in
                {"VERIFIED", "UNVERIFIED", "DISPUTED"} else self._invalid_status(),
            "status": "OBSERVATION_RECORDED_NOT_ADJUDICATED",
            "theory_assessment": "NOT_PERFORMED",
            "limitations": ["Observation and evidence are supplied by caller and not independently authenticated.",
                            "No theory is automatically confirmed, rejected, or revised."],
        }
        payload = _json(record)
        digest = hashlib.sha256(payload.encode()).hexdigest()
        with self.db:
            if self.db.execute("SELECT 1 FROM outcomes WHERE outcome_id=?",
                               (record["outcome_id"],)).fetchone():
                raise TheoryCompetitionError("outcome_id already exists")
            self.db.execute("INSERT INTO outcomes VALUES(?,?,?)", (record["outcome_id"], payload, digest))
            self._event({"type": "EXPERIMENTAL_OUTCOME_RECORDED", "outcome_id": record["outcome_id"],
                         "digest": digest, "experiment_digest": experiment_digest,
                         "verification_status": record["verification_status"]})
        return {**record, "digest": digest}

    @staticmethod
    def _invalid_status():
        raise TheoryCompetitionError("verification_status must be VERIFIED, UNVERIFIED, or DISPUTED")

    def get_prediction(self, prediction_id):
        record, digest = self._get("predictions", "prediction_id", prediction_id)
        return {**record, "digest": digest}

    def get_experiment(self, experiment_id):
        record, digest = self._get("experiments", "experiment_id", experiment_id)
        return {**record, "digest": digest}

    def get_outcome(self, outcome_id):
        record, digest = self._get("outcomes", "outcome_id", outcome_id)
        return {**record, "digest": digest}

    def verify_event_ledger(self):
        previous = GENESIS
        count = 0
        for payload, stored_previous, stored_hash in self.db.execute(
                "SELECT payload,previous_hash,record_hash FROM events ORDER BY seq"):
            if stored_previous != previous or hashlib.sha256((previous + payload).encode()).hexdigest() != stored_hash:
                return {"valid": False}
            previous = stored_hash
            count += 1
        return {"valid": True, "event_count": count, "final_hash": previous}

    def close(self):
        self.db.close()
