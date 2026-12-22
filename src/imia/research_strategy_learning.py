"""Auditable, bounded learning proposals for research-portfolio scoring strategy.

Historical prediction errors inform transparent heuristic weight proposals. This
module does not infer causality, mutate the optimizer, launch research, or
promote scientific claims. Adoption remains an external human-governed action.
"""
import hashlib
import json
import math
import sqlite3
import uuid
from datetime import datetime, timezone

from .research_portfolio_optimizer import DIMENSIONS


class StrategyLearningError(ValueError):
    """Invalid strategy-learning input or review."""


def _canonical(value):
    try:
        return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)
    except (TypeError, ValueError):
        raise StrategyLearningError("values must be finite JSON-compatible data")


def _digest(value):
    return hashlib.sha256(_canonical(value).encode("utf-8")).hexdigest()


def _unit(value, field):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(float(value)) or not 0 <= value <= 1:
        raise StrategyLearningError(field + " must be a finite number between 0 and 1")
    return float(value)


def _bounded_simplex(raw, lower, upper):
    """Project raw weights onto a bounded simplex with sum exactly one."""
    lo, hi = min(raw[d] - upper[d] for d in DIMENSIONS) - 1.0, max(raw[d] - lower[d] for d in DIMENSIONS) + 1.0
    for _ in range(100):
        shift = (lo + hi) / 2.0
        total = sum(min(upper[d], max(lower[d], raw[d] - shift)) for d in DIMENSIONS)
        if total > 1.0:
            lo = shift
        else:
            hi = shift
    result = {d:min(upper[d], max(lower[d], raw[d] - (lo + hi) / 2.0)) for d in DIMENSIONS}
    # Remove floating point residue without violating bounds.
    residue = 1.0 - sum(result.values())
    for d in DIMENSIONS:
        if abs(residue) < 1e-12:
            break
        room = upper[d] - result[d] if residue > 0 else result[d] - lower[d]
        move = math.copysign(min(abs(residue), room), residue)
        result[d] += move
        residue -= move
    return result


class AutonomousResearchStrategyLearner:
    GENESIS = "0" * 64

    def __init__(self, path=":memory:"):
        self.db = sqlite3.connect(path)
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS strategy_learning_events(
          seq INTEGER PRIMARY KEY AUTOINCREMENT, event_id TEXT UNIQUE NOT NULL,
          event_type TEXT NOT NULL, report_id TEXT, event_json TEXT NOT NULL,
          previous_hash TEXT NOT NULL, record_hash TEXT NOT NULL, created_at TEXT NOT NULL);
        CREATE TRIGGER IF NOT EXISTS strategy_events_no_update
        BEFORE UPDATE ON strategy_learning_events BEGIN SELECT RAISE(ABORT,'append-only strategy ledger'); END;
        CREATE TRIGGER IF NOT EXISTS strategy_events_no_delete
        BEFORE DELETE ON strategy_learning_events BEGIN SELECT RAISE(ABORT,'append-only strategy ledger'); END;
        """)
        self.db.commit()

    @staticmethod
    def _text(value, field):
        if not isinstance(value, str) or not value.strip():
            raise StrategyLearningError(field + " must be non-empty text")
        return value.strip()

    @classmethod
    def _weights(cls, weights):
        if not isinstance(weights, dict) or set(weights) != set(DIMENSIONS):
            raise StrategyLearningError("weights must define every optimizer dimension exactly")
        clean = {d:_unit(weights[d], "weight."+d) for d in DIMENSIONS}
        if not math.isclose(sum(clean.values()), 1.0, abs_tol=1e-9):
            raise StrategyLearningError("weights must sum to 1")
        return clean

    @classmethod
    def _observations(cls, observations):
        if not isinstance(observations, list) or not observations:
            raise StrategyLearningError("observations must be a non-empty list")
        clean, ids = [], set()
        for row in observations:
            if not isinstance(row, dict):
                raise StrategyLearningError("each observation must be an object")
            oid = cls._text(row.get("observation_id"), "observation_id")
            if oid in ids:
                raise StrategyLearningError("observation_id values must be unique")
            ids.add(oid)
            scores = row.get("dimension_scores")
            if not isinstance(scores, dict) or set(scores) != set(DIMENSIONS):
                raise StrategyLearningError("each dimension_scores must define every optimizer dimension")
            clean.append({"observation_id":oid,
                "predicted_value":_unit(row.get("predicted_value"), "predicted_value"),
                "observed_value":_unit(row.get("observed_value"), "observed_value"),
                "dimension_scores":{d:_unit(scores[d], "dimension_scores."+d) for d in DIMENSIONS},
                "domain":cls._text(row.get("domain", "unspecified"), "domain")})
        return clean

    def _append(self, event_type, report_id, event, timestamp):
        row = self.db.execute("SELECT record_hash FROM strategy_learning_events ORDER BY seq DESC LIMIT 1").fetchone()
        previous = row[0] if row else self.GENESIS
        record_hash = _digest({"event":event,"event_type":event_type,"report_id":report_id,"previous_hash":previous})
        with self.db:
            self.db.execute("INSERT INTO strategy_learning_events(event_id,event_type,report_id,event_json,previous_hash,record_hash,created_at) VALUES(?,?,?,?,?,?,?)",
                (str(uuid.uuid4()),event_type,report_id,_canonical(event),previous,record_hash,timestamp))
        return previous, record_hash

    def learn(self, *, strategy_id, observations, current_weights,
              minimum_observations=8, learning_rate=0.25, max_weight_delta=0.05,
              ridge=0.05, minimum_feature_variance=1e-6, now=None):
        strategy_id = self._text(strategy_id, "strategy_id")
        rows = self._observations(observations)
        weights = self._weights(current_weights)
        if isinstance(minimum_observations, bool) or not isinstance(minimum_observations, int) or minimum_observations < 2:
            raise StrategyLearningError("minimum_observations must be an integer of at least 2")
        if not 0 < float(learning_rate) <= 1 or not math.isfinite(float(learning_rate)):
            raise StrategyLearningError("learning_rate must be finite and in (0, 1]")
        if not 0 < float(max_weight_delta) <= 0.25 or not math.isfinite(float(max_weight_delta)):
            raise StrategyLearningError("max_weight_delta must be finite and in (0, 0.25]")
        if not 0 < float(ridge) <= 1 or not math.isfinite(float(ridge)):
            raise StrategyLearningError("ridge must be finite and in (0, 1]")
        if not 0 < float(minimum_feature_variance) <= 0.25 or not math.isfinite(float(minimum_feature_variance)):
            raise StrategyLearningError("minimum_feature_variance must be finite and in (0, 0.25]")
        timestamp = now or datetime.now(timezone.utc)
        if not isinstance(timestamp, datetime) or timestamp.tzinfo is None:
            raise StrategyLearningError("now must be timezone-aware")
        created = timestamp.astimezone(timezone.utc).isoformat()
        residuals = [r["observed_value"] - r["predicted_value"] for r in rows]
        mean_residual = sum(residuals) / len(rows)
        rmse = math.sqrt(sum(x*x for x in residuals) / len(rows))
        diagnostics, raw = {}, dict(weights)
        enough = len(rows) >= minimum_observations
        for dimension in DIMENSIONS:
            xs = [r["dimension_scores"][dimension] for r in rows]
            mean_x = sum(xs) / len(xs)
            variance = sum((x-mean_x)**2 for x in xs) / len(xs)
            covariance = sum((x-mean_x)*(e-mean_residual) for x,e in zip(xs,residuals)) / len(xs)
            eligible = enough and variance >= minimum_feature_variance
            gradient = covariance / (variance + ridge) if eligible else 0.0
            delta = max(-max_weight_delta, min(max_weight_delta, learning_rate * gradient)) if eligible else 0.0
            raw[dimension] = weights[dimension] + delta
            diagnostics[dimension] = {"feature_variance":variance,"residual_covariance":covariance,
                "bounded_proposed_delta":delta,"eligible":eligible,
                "reason":"CALIBRATED_FROM_HISTORY" if eligible else
                    "INSUFFICIENT_HISTORY" if not enough else "INSUFFICIENT_FEATURE_VARIATION"}
        lower = {d:max(0.0, weights[d]-max_weight_delta) for d in DIMENSIONS}
        upper = {d:min(1.0, weights[d]+max_weight_delta) for d in DIMENSIONS}
        proposed = _bounded_simplex(raw, lower, upper) if enough and any(x["eligible"] for x in diagnostics.values()) else dict(weights)
        proposal = {"schema":"imia.autonomous-research-strategy-learning/1.0",
            "report_id":str(uuid.uuid4()),"strategy_id":strategy_id,"created_at":created,
            "observation_count":len(rows),"minimum_observations":minimum_observations,
            "sample_sufficient":enough,"prediction_error":{"mean_signed_error":mean_residual,"rmse":rmse},
            "current_weights":weights,"proposed_weights":proposed,
            "weight_deltas":{d:proposed[d]-weights[d] for d in DIMENSIONS},
            "dimension_diagnostics":diagnostics,
            "domain_sample_counts":{d:sum(r["domain"]==d for r in rows) for d in sorted({r["domain"] for r in rows})},
            "decision":"HUMAN_REVIEW_REQUIRED",
            "controls":{"optimizer_weights_mutated":False,"portfolio_reoptimized":False,
                "projects_started":False,"resources_committed":False,"claim_state_changed":False},
            "epistemic_limits":[
                "Residual-feature associations are calibration signals, not causal effects or proof that a dimension creates research value.",
                "Predicted and observed values are caller-supplied and must share a preregistered, comparable outcome definition.",
                "Small samples, selection bias, delayed outcomes, domain shifts, and unobserved confounding can distort recommendations.",
                "The bounded simplex projection preserves nonnegative weights summing to one and limits each final dimension change.",
                "This module emits a proposal only; a human governance process must review and separately adopt any weights."
            ]}
        _canonical(proposal)
        previous, record_hash = self._append("WEIGHT_PROPOSAL", proposal["report_id"], proposal, created)
        return {**proposal,"previous_hash":previous,"record_hash":record_hash}

    def record_review(self, *, report_id, reviewer_id, decision, rationale, now=None):
        report_id = self._text(report_id, "report_id")
        reviewer_id = self._text(reviewer_id, "reviewer_id")
        rationale = self._text(rationale, "rationale")
        if decision not in {"APPROVE_FOR_EXTERNAL_ADOPTION", "REJECT", "REQUEST_REVISION"}:
            raise StrategyLearningError("unsupported review decision")
        row = self.db.execute("SELECT event_json FROM strategy_learning_events WHERE report_id=? AND event_type='WEIGHT_PROPOSAL'",(report_id,)).fetchone()
        if row is None:
            raise StrategyLearningError("unknown strategy proposal")
        timestamp = now or datetime.now(timezone.utc)
        if not isinstance(timestamp, datetime) or timestamp.tzinfo is None:
            raise StrategyLearningError("now must be timezone-aware")
        review = {"schema":"imia.strategy-learning-review/1.0","report_id":report_id,
            "reviewer_id":reviewer_id,"decision":decision,"rationale":rationale,
            "created_at":timestamp.astimezone(timezone.utc).isoformat(),
            "controls":{"optimizer_mutated":False,"weights_adopted_here":False}}
        previous, record_hash = self._append("HUMAN_REVIEW", report_id, review, review["created_at"])
        return {**review,"previous_hash":previous,"record_hash":record_hash}

    def verify_ledger(self):
        previous, checked = self.GENESIS, 0
        for event_type, report_id, raw, prev, stored in self.db.execute(
            "SELECT event_type,report_id,event_json,previous_hash,record_hash FROM strategy_learning_events ORDER BY seq"):
            actual = _digest({"event":json.loads(raw),"event_type":event_type,"report_id":report_id,"previous_hash":prev})
            if prev != previous or actual != stored:
                return {"valid":False,"records_checked":checked,"failed_sequence":checked+1}
            previous, checked = stored, checked+1
        return {"valid":True,"records_checked":checked,"head_hash":previous}

    def close(self):
        self.db.close()
