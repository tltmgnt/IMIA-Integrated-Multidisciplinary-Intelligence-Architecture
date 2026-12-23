"""M44: preregistered experimental discrimination and prediction evaluation.

This module records theory-linked predictions, frozen experiment protocols,
observations, and descriptive likelihood comparisons. It does not run experiments,
authenticate measurements, or declare a theory true.
"""
import hashlib
import json
import math
import re
import sqlite3
import uuid
from datetime import datetime, timezone

HEX64 = re.compile(r"^[0-9a-f]{64}$")
GENESIS = "0" * 64


class ExperimentalDiscriminationError(ValueError):
    """Invalid prediction, protocol, observation, or comparison."""


def _json(value):
    try:
        return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)
    except (TypeError, ValueError):
        raise ExperimentalDiscriminationError("records must be finite JSON-compatible values")


def _required(value, field):
    if not isinstance(value, str) or not value.strip():
        raise ExperimentalDiscriminationError(field + " must be non-empty text")
    return value.strip()


def _timestamp(value, field):
    _required(value, field)
    try:
        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        raise ExperimentalDiscriminationError(field + " must be timezone-aware ISO-8601")
    if dt.tzinfo is None:
        raise ExperimentalDiscriminationError(field + " must include timezone")
    return dt.astimezone(timezone.utc).isoformat()


def _distribution(value, outcomes, field):
    if not isinstance(value, dict) or set(value) != set(outcomes):
        raise ExperimentalDiscriminationError(field + " must assign every outcome exactly once")
    normalized = {}
    for outcome in outcomes:
        p = value[outcome]
        if isinstance(p, bool) or not isinstance(p, (int, float)) or not math.isfinite(p) or p < 0 or p > 1:
            raise ExperimentalDiscriminationError(field + " probabilities must be finite values in [0,1]")
        normalized[outcome] = float(p)
    if not math.isclose(sum(normalized.values()), 1.0, rel_tol=0.0, abs_tol=1e-9):
        raise ExperimentalDiscriminationError(field + " probabilities must sum to 1")
    return normalized


class AutonomousScientificExperimentalDiscrimination:
    """Append-only registry for testable predictions and preregistered experiments."""

    def __init__(self, path=":memory:"):
        self.db = sqlite3.connect(path)
        self.db.execute("PRAGMA foreign_keys=ON")
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS predictions(
          prediction_id TEXT PRIMARY KEY, payload TEXT NOT NULL, digest TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS protocols(
          protocol_id TEXT PRIMARY KEY, payload TEXT NOT NULL, digest TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS observations(
          observation_id TEXT PRIMARY KEY, payload TEXT NOT NULL, digest TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS analyses(
          analysis_id TEXT PRIMARY KEY, payload TEXT NOT NULL, digest TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS events(
          seq INTEGER PRIMARY KEY AUTOINCREMENT, payload TEXT NOT NULL,
          previous_hash TEXT NOT NULL, record_hash TEXT NOT NULL);
        CREATE TRIGGER IF NOT EXISTS predictions_no_update BEFORE UPDATE ON predictions
          BEGIN SELECT RAISE(ABORT, 'predictions are immutable'); END;
        CREATE TRIGGER IF NOT EXISTS predictions_no_delete BEFORE DELETE ON predictions
          BEGIN SELECT RAISE(ABORT, 'predictions are immutable'); END;
        CREATE TRIGGER IF NOT EXISTS protocols_no_update BEFORE UPDATE ON protocols
          BEGIN SELECT RAISE(ABORT, 'protocols are immutable'); END;
        CREATE TRIGGER IF NOT EXISTS protocols_no_delete BEFORE DELETE ON protocols
          BEGIN SELECT RAISE(ABORT, 'protocols are immutable'); END;
        CREATE TRIGGER IF NOT EXISTS observations_no_update BEFORE UPDATE ON observations
          BEGIN SELECT RAISE(ABORT, 'observations are immutable'); END;
        CREATE TRIGGER IF NOT EXISTS observations_no_delete BEFORE DELETE ON observations
          BEGIN SELECT RAISE(ABORT, 'observations are immutable'); END;
        CREATE TRIGGER IF NOT EXISTS analyses_no_update BEFORE UPDATE ON analyses
          BEGIN SELECT RAISE(ABORT, 'analyses are immutable'); END;
        CREATE TRIGGER IF NOT EXISTS analyses_no_delete BEFORE DELETE ON analyses
          BEGIN SELECT RAISE(ABORT, 'analyses are immutable'); END;
        CREATE TRIGGER IF NOT EXISTS events_no_update BEFORE UPDATE ON events
          BEGIN SELECT RAISE(ABORT, 'event history is append-only'); END;
        CREATE TRIGGER IF NOT EXISTS events_no_delete BEFORE DELETE ON events
          BEGIN SELECT RAISE(ABORT, 'event history is append-only'); END;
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

    def _get(self, table, key_col, key):
        row = self.db.execute("SELECT payload,digest FROM " + table + " WHERE " + key_col + "=?",
                              (key,)).fetchone()
        if not row:
            raise ExperimentalDiscriminationError("unknown " + key_col + ": " + key)
        return json.loads(row[0]), row[1]

    def register_prediction(self, prediction):
        if not isinstance(prediction, dict) or prediction.get("schema") != "imia.theory-prediction/1.0":
            raise ExperimentalDiscriminationError("theory-prediction/1.0 record required")
        _required(prediction.get("prediction_id"), "prediction_id")
        _required(prediction.get("theory_id"), "theory_id")
        _required(prediction.get("theory_revision"), "theory_revision")
        _required(prediction.get("theory_digest"), "theory_digest")
        _required(prediction.get("target_variable"), "target_variable")
        _required(prediction.get("prediction_basis"), "prediction_basis")
        _timestamp(prediction.get("issued_at"), "issued_at")
        outcomes = prediction.get("outcome_space")
        if not isinstance(outcomes, list) or len(outcomes) < 2 or len(set(outcomes)) != len(outcomes):
            raise ExperimentalDiscriminationError("outcome_space must contain at least two unique outcomes")
        if any(not isinstance(x, str) or not x.strip() for x in outcomes):
            raise ExperimentalDiscriminationError("outcomes must be non-empty strings")
        _distribution(prediction.get("probabilities"), outcomes, "probabilities")
        if not isinstance(prediction.get("assumptions", []), list):
            raise ExperimentalDiscriminationError("assumptions must be a list")
        payload = _json(prediction)
        digest = hashlib.sha256(payload.encode()).hexdigest()
        old = self.db.execute("SELECT digest FROM predictions WHERE prediction_id=?",
                              (prediction["prediction_id"],)).fetchone()
        if old and old[0] != digest:
            raise ExperimentalDiscriminationError("prediction ID already exists with different content")
        with self.db:
            self.db.execute("INSERT OR IGNORE INTO predictions VALUES(?,?,?)",
                            (prediction["prediction_id"], payload, digest))
            self._event({"type":"PREDICTION_REGISTERED","prediction_id":prediction["prediction_id"],
                         "digest":digest,"theory_digest":prediction["theory_digest"]})
        return {"prediction_id":prediction["prediction_id"],"digest":digest,"registered":True}

    def preregister_protocol(self, protocol):
        if not isinstance(protocol, dict) or protocol.get("schema") != "imia.experiment-protocol/1.0":
            raise ExperimentalDiscriminationError("experiment-protocol/1.0 record required")
        pid = _required(protocol.get("protocol_id"), "protocol_id")
        _required(protocol.get("title"), "title")
        _required(protocol.get("hypothesis"), "hypothesis")
        _required(protocol.get("method"), "method")
        _required(protocol.get("measurement_plan"), "measurement_plan")
        _required(protocol.get("analysis_plan"), "analysis_plan")
        _required(protocol.get("deviation_policy"), "deviation_policy")
        _required(protocol.get("preregistered_by"), "preregistered_by")
        _timestamp(protocol.get("preregistered_at"), "preregistered_at")
        prediction_ids = protocol.get("prediction_ids")
        if not isinstance(prediction_ids, list) or len(prediction_ids) < 2 or len(set(prediction_ids)) != len(prediction_ids):
            raise ExperimentalDiscriminationError("protocol requires at least two distinct theory predictions")
        predictions = []
        outcome_space = None
        for prediction_id in prediction_ids:
            p, digest = self._get("predictions", "prediction_id", _required(prediction_id, "prediction_id"))
            if outcome_space is None:
                outcome_space = p["outcome_space"]
            elif set(outcome_space) != set(p["outcome_space"]):
                raise ExperimentalDiscriminationError("competing predictions must share an outcome space")
            predictions.append({"prediction_id":prediction_id,"digest":digest,
                                "theory_id":p["theory_id"],"theory_revision":p["theory_revision"],
                                "theory_digest":p["theory_digest"]})
        record = {**protocol,"prediction_snapshots":predictions,
                  "outcome_space":outcome_space,"status":"PREREGISTERED_FROZEN"}
        payload = _json(record)
        digest = hashlib.sha256(payload.encode()).hexdigest()
        old = self.db.execute("SELECT digest FROM protocols WHERE protocol_id=?", (pid,)).fetchone()
        if old and old[0] != digest:
            raise ExperimentalDiscriminationError("protocol ID already exists with different content")
        with self.db:
            self.db.execute("INSERT OR IGNORE INTO protocols VALUES(?,?,?)",(pid,payload,digest))
            self._event({"type":"PROTOCOL_PREREGISTERED","protocol_id":pid,"digest":digest,
                         "prediction_ids":prediction_ids})
        return {"protocol_id":pid,"digest":digest,"status":"PREREGISTERED_FROZEN"}

    def record_observation(self, *, protocol_id, observed_outcome, observed_at,
                           recorded_at, observer, measurement_ref, provenance,
                           deviations=None):
        protocol, protocol_digest = self._get("protocols","protocol_id",protocol_id)
        if observed_outcome not in protocol["outcome_space"]:
            raise ExperimentalDiscriminationError("observed outcome is outside preregistered outcome space")
        deviations = deviations or []
        if not isinstance(deviations,list) or any(not isinstance(x,str) or not x.strip() for x in deviations):
            raise ExperimentalDiscriminationError("deviations must be a list of non-empty strings")
        record = {"schema":"imia.experimental-observation/1.0","observation_id":uuid.uuid4().hex,
          "protocol_id":protocol_id,"protocol_digest":protocol_digest,
          "observed_outcome":observed_outcome,"observed_at":_timestamp(observed_at,"observed_at"),
          "recorded_at":_timestamp(recorded_at,"recorded_at"),
          "observer":_required(observer,"observer"),"measurement_ref":_required(measurement_ref,"measurement_ref"),
          "provenance":_required(provenance,"provenance"),"deviations":deviations,
          "status":"OBSERVATION_RECORDED_NOT_INDEPENDENTLY_AUTHENTICATED"}
        payload=_json(record); digest=hashlib.sha256(payload.encode()).hexdigest()
        with self.db:
            self.db.execute("INSERT INTO observations VALUES(?,?,?)",(record["observation_id"],payload,digest))
            self._event({"type":"OBSERVATION_RECORDED","observation_id":record["observation_id"],
                         "digest":digest,"protocol_digest":protocol_digest})
        return {**record,"digest":digest}

    def analyze_observation(self, observation_id):
        observation, odigest = self._get("observations","observation_id",observation_id)
        protocol, pdigest = self._get("protocols","protocol_id",observation["protocol_id"])
        results=[]
        for snapshot in protocol["prediction_snapshots"]:
            prediction, digest = self._get("predictions","prediction_id",snapshot["prediction_id"])
            if digest != snapshot["digest"]:
                raise ExperimentalDiscriminationError("prediction snapshot integrity mismatch")
            probability = prediction["probabilities"][observation["observed_outcome"]]
            results.append({"prediction_id":snapshot["prediction_id"],
              "theory_id":snapshot["theory_id"],"theory_revision":snapshot["theory_revision"],
              "probability_assigned_to_observed_outcome":probability,
              "negative_log_likelihood":None if probability == 0 else -math.log(probability),
              "zero_probability_observation":probability == 0})
        record={"schema":"imia.experimental-analysis/1.0","analysis_id":uuid.uuid4().hex,
          "observation_id":observation_id,"observation_digest":odigest,
          "protocol_id":protocol["protocol_id"],"protocol_digest":pdigest,
          "observed_outcome":observation["observed_outcome"],"prediction_assessments":results,
          "deviations":observation["deviations"],
          "interpretation":"DESCRIPTIVE_PREDICTIVE_COMPARISON_ONLY",
          "selection":"NO_AUTOMATIC_THEORY_SELECTION",
          "limitations":["Observed measurement and provenance are not independently authenticated.",
            "Likelihoods are conditional on supplied predictions and preregistered outcome definitions.",
            "A zero-probability observation flags model-data tension; it does not by itself prove a theory false.",
            "Deviations require human assessment before confirmatory interpretation."]}
        payload=_json(record); digest=hashlib.sha256(payload.encode()).hexdigest()
        with self.db:
            self.db.execute("INSERT INTO analyses VALUES(?,?,?)",(record["analysis_id"],payload,digest))
            self._event({"type":"OBSERVATION_ANALYZED","analysis_id":record["analysis_id"],
                         "digest":digest,"observation_digest":odigest})
        return {**record,"digest":digest}

    def rank_experiment_discrimination(self, prediction_ids):
        if not isinstance(prediction_ids,list) or len(prediction_ids)<2 or len(set(prediction_ids))!=len(prediction_ids):
            raise ExperimentalDiscriminationError("at least two distinct predictions required")
        predictions=[self._get("predictions","prediction_id",x)[0] for x in prediction_ids]
        space=predictions[0]["outcome_space"]
        if any(set(p["outcome_space"])!=set(space) for p in predictions[1:]):
            raise ExperimentalDiscriminationError("predictions must share outcome space")
        pairwise=[]
        for i in range(len(predictions)):
            for j in range(i+1,len(predictions)):
                a=predictions[i]["probabilities"]; b=predictions[j]["probabilities"]
                tv=0.5*sum(abs(a[o]-b[o]) for o in space)
                pairwise.append({"prediction_a":prediction_ids[i],"prediction_b":prediction_ids[j],
                                 "total_variation_distance":tv})
        minimum=min(x["total_variation_distance"] for x in pairwise)
        return {"schema":"imia.experiment-discrimination-design/1.0",
          "prediction_ids":prediction_ids,"pairwise_separation":pairwise,
          "minimum_pairwise_separation":minimum,
          "design_interpretation":"Larger separation indicates greater theoretical distinguishability under the supplied predictive distributions.",
          "selection":"DESIGN_AID_ONLY_NO_AUTOMATIC_EXPERIMENT_SELECTION",
          "limitations":["Depends entirely on caller-supplied predictive distributions and outcome space.",
            "Does not account for cost, feasibility, safety, confounding, power, or measurement error.",
            "Does not establish that any prediction or theory is scientifically valid."]}

    def verify_event_ledger(self):
        previous=GENESIS
        for payload,stored_prev,stored_hash in self.db.execute(
            "SELECT payload,previous_hash,record_hash FROM events ORDER BY seq"):
            if stored_prev!=previous or hashlib.sha256((previous+payload).encode()).hexdigest()!=stored_hash:
                return {"valid":False}
            previous=stored_hash
        return {"valid":True,"event_count":self.db.execute("SELECT COUNT(*) FROM events").fetchone()[0],
                "final_hash":previous}

    def close(self):
        self.db.close()
