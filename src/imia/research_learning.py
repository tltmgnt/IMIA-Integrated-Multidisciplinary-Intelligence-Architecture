"""Evidence-linked forecast evaluation and conservative research reprioritization."""
from __future__ import annotations

import hashlib
import hmac
import json
import math
from collections import defaultdict
from collections.abc import Callable
from dataclasses import asdict, dataclass
from functools import wraps
from threading import RLock
from types import MappingProxyType
from typing import Any

SCHEMA = "imia.research-learning-ledger.v3"
OUTCOME_STATUSES = frozenset({"SUCCESS", "FAILURE", "ABANDONED", "INCONCLUSIVE"})
SCORED_OUTCOMES = frozenset({"SUCCESS", "FAILURE"})


def _synchronized(method):
    @wraps(method)
    def wrapped(self, *args, **kwargs):
        with self._lock:
            return method(self, *args, **kwargs)
    return wrapped


def _canonical(value: Any) -> bytes:
    return json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
        allow_nan=False,
    ).encode("utf-8")


def canonical_digest(value: Any) -> str:
    return hashlib.sha256(_canonical(value)).hexdigest()


def _finite_number(value: Any, name: str, *, minimum: float = 0.0,
                   maximum: float | None = None) -> float:
    if (isinstance(value, bool) or not isinstance(value, (int, float))
            or not math.isfinite(value) or value < minimum
            or (maximum is not None and value > maximum)):
        raise ValueError(f"{name} must be a finite number in the allowed range")
    return float(value)


@dataclass(frozen=True)
class ResearchForecast:
    forecast_id: str
    session_id: str
    candidate_id: str
    question_id: str
    action: str
    predicted_success_probability: float
    baseline_success_probability: float
    baseline_id: str
    predicted_cost: float
    predicted_information_gain: float
    predicted_uncertainty_reduction: float
    predicted_feasibility: float
    predicted_risk: float
    forecasted_at: float
    forecast_digest: str


@dataclass(frozen=True)
class ResearchOutcome:
    outcome_id: str
    forecast_id: str
    status: str
    actual_cost: float
    actual_information_gain: float | None
    actual_uncertainty_reduction: float | None
    evidence_ref: str
    evidence_source_id: str
    evidence_digest: str
    evidence_payload: Any
    evidence_verified: bool
    evidence_verification_status: str
    observed_at: float
    outcome_digest: str


class ResearchLearningLedger:
    """Append-only in-memory forecast/outcome ledger; evidence authenticity is external."""

    def __init__(
        self,
        *,
        evidence_verifier: Callable[[dict[str, Any]], bool] | None = None,
    ) -> None:
        if evidence_verifier is not None and not callable(evidence_verifier):
            raise TypeError("evidence_verifier must be callable or None")
        self._evidence_verifier = evidence_verifier
        self._lock = RLock()
        self._forecasts: dict[str, ResearchForecast] = {}
        self._outcomes: dict[str, ResearchOutcome] = {}
        self._priority_overrides: dict[str, dict[str, float]] = defaultdict(dict)
        self._priority_review_history: dict[str, list[dict[str, Any]]] = defaultdict(list)

    @property
    def forecasts(self):
        with self._lock:
            return MappingProxyType(dict(self._forecasts))

    @property
    def outcomes(self):
        with self._lock:
            return MappingProxyType(dict(self._outcomes))

    @_synchronized
    def register_forecast(
        self,
        *,
        forecast_id: str,
        session_id: str,
        candidate_id: str,
        question_id: str,
        action: str,
        predicted_success_probability: float,
        baseline_success_probability: float,
        baseline_id: str,
        predicted_cost: float,
        predicted_information_gain: float,
        predicted_uncertainty_reduction: float,
        predicted_feasibility: float,
        predicted_risk: float,
        forecasted_at: float,
    ) -> dict[str, Any]:
        for name, value in (
            ("forecast_id", forecast_id), ("session_id", session_id),
            ("candidate_id", candidate_id), ("question_id", question_id),
            ("action", action), ("baseline_id", baseline_id),
        ):
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} must be a non-empty string")
        if forecast_id in self._forecasts:
            raise ValueError(f"forecast already registered: {forecast_id}")
        probabilities = {
            name: _finite_number(value, name, maximum=1.0)
            for name, value in (
                ("predicted_success_probability", predicted_success_probability),
                ("baseline_success_probability", baseline_success_probability),
                ("predicted_information_gain", predicted_information_gain),
                ("predicted_uncertainty_reduction", predicted_uncertainty_reduction),
                ("predicted_feasibility", predicted_feasibility),
                ("predicted_risk", predicted_risk),
            )
        }
        cost = _finite_number(predicted_cost, "predicted_cost")
        timestamp = _finite_number(forecasted_at, "forecasted_at")
        payload = {
            "forecast_id": forecast_id, "session_id": session_id,
            "candidate_id": candidate_id, "question_id": question_id,
            "action": action, **probabilities, "baseline_id": baseline_id,
            "predicted_cost": cost, "forecasted_at": timestamp,
        }
        record = ResearchForecast(
            **payload, forecast_digest=canonical_digest(payload),
        )
        self._forecasts[forecast_id] = record
        return asdict(record)

    @_synchronized
    def record_outcome(
        self,
        *,
        outcome_id: str,
        forecast_id: str,
        status: str,
        actual_cost: float,
        evidence_ref: str,
        evidence_source_id: str,
        evidence_payload: Any,
        evidence_digest: str,
        observed_at: float,
        actual_information_gain: float | None = None,
        actual_uncertainty_reduction: float | None = None,
    ) -> dict[str, Any]:
        for name, value in (
            ("outcome_id", outcome_id), ("forecast_id", forecast_id),
            ("evidence_ref", evidence_ref), ("evidence_source_id", evidence_source_id),
        ):
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} must be a non-empty string")
        if outcome_id in {item.outcome_id for item in self._outcomes.values()}:
            raise ValueError(f"outcome already registered: {outcome_id}")
        forecast = self._forecasts.get(forecast_id)
        if forecast is None:
            raise KeyError(f"unknown forecast: {forecast_id}")
        if forecast_id in self._outcomes:
            raise ValueError(f"forecast already has a terminal outcome: {forecast_id}")
        if not isinstance(status, str) or status not in OUTCOME_STATUSES:
            raise ValueError("status must be SUCCESS, FAILURE, ABANDONED, or INCONCLUSIVE")
        cost = _finite_number(actual_cost, "actual_cost")
        timestamp = _finite_number(observed_at, "observed_at")
        info = (
            None if actual_information_gain is None else
            _finite_number(actual_information_gain, "actual_information_gain", maximum=1.0)
        )
        uncertainty = (
            None if actual_uncertainty_reduction is None else
            _finite_number(
                actual_uncertainty_reduction, "actual_uncertainty_reduction", maximum=1.0
            )
        )
        if status in SCORED_OUTCOMES and (info is None or uncertainty is None):
            raise ValueError(
                "SUCCESS and FAILURE outcomes require measured information and uncertainty changes"
            )
        try:
            actual_evidence_digest = canonical_digest(evidence_payload)
        except (TypeError, ValueError) as exc:
            raise ValueError("evidence_payload must be finite canonical JSON data") from exc
        if timestamp < forecast.forecasted_at:
            raise ValueError("observed_at cannot precede the registered forecast")
        if (not isinstance(evidence_digest, str) or len(evidence_digest) != 64
                or not hmac.compare_digest(actual_evidence_digest, evidence_digest)):
            raise ValueError("evidence_digest does not match retained evidence_payload")
        outcome_payload = {
            "outcome_id": outcome_id, "forecast_id": forecast_id,
            "status": status, "actual_cost": cost,
            "actual_information_gain": info,
            "actual_uncertainty_reduction": uncertainty,
            "evidence_ref": evidence_ref, "evidence_source_id": evidence_source_id,
            "evidence_digest": evidence_digest,
            "evidence_payload": json.loads(_canonical(evidence_payload)),
            "observed_at": timestamp,
        }
        verification_status = "NO_VERIFIER"
        if self._evidence_verifier is not None:
            verification_request = {
                "schema": "imia.research-outcome-evidence-verification.v1",
                "forecast": asdict(forecast),
                "outcome": {key: value for key, value in outcome_payload.items()
                            if key != "evidence_payload"},
                "evidence_payload": json.loads(_canonical(evidence_payload)),
            }
            try:
                verified = self._evidence_verifier(verification_request)
            except Exception:  # noqa: BLE001 - external evidence verifier failures fail closed
                verification_status = "VERIFIER_ERROR"
            else:
                verification_status = "VERIFIED" if verified is True else "REJECTED"
        payload = {
            **outcome_payload,
            "evidence_verified": verification_status == "VERIFIED",
            "evidence_verification_status": verification_status,
        }
        record = ResearchOutcome(
            **payload, outcome_digest=canonical_digest(outcome_payload),
        )
        self._outcomes[forecast_id] = record
        return asdict(record)

    @_synchronized
    def report(self, session_id: str) -> dict[str, Any]:
        if not isinstance(session_id, str) or not session_id.strip():
            raise ValueError("session_id must be non-empty")
        forecasts = {
            key: value for key, value in self._forecasts.items()
            if value.session_id == session_id
        }
        outcomes = [
            self._outcomes[key] for key in forecasts if key in self._outcomes
        ]
        verified_outcomes = [item for item in outcomes if item.evidence_verified]
        scored = [
            (forecasts[item.forecast_id], item)
            for item in verified_outcomes if item.status in SCORED_OUTCOMES
        ]
        brier_model = [
            (forecast.predicted_success_probability - (outcome.status == "SUCCESS")) ** 2
            for forecast, outcome in scored
        ]
        brier_baseline = [
            (forecast.baseline_success_probability - (outcome.status == "SUCCESS")) ** 2
            for forecast, outcome in scored
        ]
        cost_errors = [
            abs(forecasts[item.forecast_id].predicted_cost - item.actual_cost)
            for item in verified_outcomes
        ]
        information_errors = [
            abs(forecasts[item.forecast_id].predicted_information_gain
                - item.actual_information_gain)
            for item in verified_outcomes if item.actual_information_gain is not None
        ]
        uncertainty_errors = [
            abs(forecasts[item.forecast_id].predicted_uncertainty_reduction
                - item.actual_uncertainty_reduction)
            for item in verified_outcomes if item.actual_uncertainty_reduction is not None
        ]
        action_groups: dict[str, list[tuple[ResearchForecast, ResearchOutcome]]] = defaultdict(list)
        for forecast, outcome in scored:
            action_groups[forecast.action].append((forecast, outcome))
        recommendations = []
        current_overrides = self.priority_overrides_for_session(session_id)
        for action, records in sorted(action_groups.items()):
            successes = sum(item.status == "SUCCESS" for _, item in records)
            failures = sum(item.status == "FAILURE" for _, item in records)
            count = successes + failures
            posterior_mean = (successes + 1) / (count + 2)
            baseline_mean = sum(
                forecast.baseline_success_probability for forecast, _ in records
            ) / count
            recommendations.append({
                "action": action, "scored_outcomes": count,
                "successes": successes, "failures": failures,
                "beta_prior": {"alpha": 1, "beta": 1},
                "posterior_mean_success_rate": round(posterior_mean, 12),
                "mean_baseline_success_probability": round(baseline_mean, 12),
                "recommendation": (
                    "ELIGIBLE_FOR_HUMAN_PRIORITY_REVIEW" if count >= 3
                    else "INSUFFICIENT_OUTCOMES_NO_PRIORITY_CHANGE"
                ),
                "current_priority_adjustment": current_overrides.get(action, 0.0),
                "priority_changed_automatically": False,
            })
        metrics = {
            "forecast_count": len(forecasts),
            "outcome_count": len(outcomes),
            "verified_outcome_count": len(verified_outcomes),
            "unverified_outcome_count": len(outcomes) - len(verified_outcomes),
            "scored_outcome_count": len(scored),
            "success_count": sum(item.status == "SUCCESS" for item in verified_outcomes),
            "failure_count": sum(item.status == "FAILURE" for item in verified_outcomes),
            "unverified_success_count": sum(
                item.status == "SUCCESS" and not item.evidence_verified for item in outcomes
            ),
            "unverified_failure_count": sum(
                item.status == "FAILURE" and not item.evidence_verified for item in outcomes
            ),
            "abandoned_count": sum(item.status == "ABANDONED" for item in outcomes),
            "inconclusive_count": sum(item.status == "INCONCLUSIVE" for item in outcomes),
            "brier_score_model": _mean(brier_model),
            "brier_score_baseline": _mean(brier_baseline),
            "brier_skill_vs_baseline": (
                round(1 - _mean(brier_model) / _mean(brier_baseline), 12)
                if brier_model and _mean(brier_baseline) not in (None, 0.0) else None
            ),
            "mean_absolute_cost_error": _mean(cost_errors),
            "mean_absolute_information_gain_error": _mean(information_errors),
            "mean_absolute_uncertainty_reduction_error": _mean(uncertainty_errors),
        }
        return {
            "schema": SCHEMA, "session_id": session_id,
            "metrics": metrics, "priority_recommendations": recommendations,
            "priority_overrides": current_overrides,
            "priority_changed_by_human_approval": bool(current_overrides),
            "priority_changed_automatically": False,
            "forecasts": [asdict(forecasts[key]) for key in sorted(forecasts)],
            "outcomes": [asdict(item) for item in sorted(outcomes, key=lambda x: x.outcome_id)],
            "learning_effective": False,
            "knowledge_promoted": False,
            "scientific_truth_established": False,
            "limitations": [
                "Forecast probabilities and baseline forecasts are caller-supplied estimates.",
                (
                    "Only outcomes accepted by the configured evidence_verifier contribute to "
                    "Brier scores and priority recommendations."
                ),
                (
                    "Without an evidence_verifier, outcomes are retained as unverified and "
                    "cannot drive priority review."
                ),
                (
                    "Outcome evidence digests establish consistency, not source authenticity "
                    "or measurement validity."
                ),
                (
                    "ABANDONED and INCONCLUSIVE investigations are retained but excluded from "
                    "binary success calibration."
                ),
                (
                    "Beta(1,1) posterior means are descriptive small-sample summaries, not "
                    "calibrated probabilities or causal effects."
                ),
                (
                    "Priority recommendations require human approval; approved bounded "
                    "adjustments affect future candidate scores but never mutate planner "
                    "weights or scheduler resource limits."
                ),
            ],
        }

    @_synchronized
    def priority_overrides_for_session(self, session_id: str) -> dict[str, float]:
        if not isinstance(session_id, str) or not session_id.strip():
            raise ValueError("session_id must be non-empty")
        return dict(self._priority_overrides.get(session_id, {}))

    @_synchronized
    def _apply_priority_override(
        self,
        session_id: str,
        action: str,
        adjustment: float,
        *,
        approval_record_id: str,
        approval_request_digest: str,
        approver_id: str,
        reason_digest: str,
        report_digest: str,
        approved_at: float,
    ) -> dict[str, Any]:
        if not isinstance(session_id, str) or not session_id.strip():
            raise ValueError("session_id must be non-empty")
        if not isinstance(action, str) or not action.strip():
            raise ValueError("action must be non-empty")
        value = _finite_number(adjustment, "adjustment", minimum=-0.25, maximum=0.25)
        for name, item in (
            ("approval_record_id", approval_record_id),
            ("approval_request_digest", approval_request_digest),
            ("approver_id", approver_id),
            ("reason_digest", reason_digest),
        ):
            if not isinstance(item, str) or not item.strip():
                raise ValueError(f"{name} must be non-empty")
        timestamp = _finite_number(approved_at, "approved_at")
        if not isinstance(report_digest, str) or len(report_digest) != 64:
            raise ValueError("report_digest must be a SHA-256 hex digest")
        report = self.report(session_id)
        if not hmac.compare_digest(canonical_digest(report), report_digest):
            raise ValueError("learning report changed after priority approval was requested")
        recommendation = next(
            (item for item in report["priority_recommendations"]
             if item["action"] == action),
            None,
        )
        if (
            recommendation is None
            or recommendation["recommendation"] != "ELIGIBLE_FOR_HUMAN_PRIORITY_REVIEW"
        ):
            raise ValueError("action has not met the minimum outcome threshold for priority review")
        previous = self.priority_overrides_for_session(session_id).get(action, 0.0)
        payload = {
            "session_id": session_id, "action": action,
            "previous_adjustment": previous, "new_adjustment": value,
            "approval_record_id": approval_record_id,
            "approval_request_digest": approval_request_digest,
            "approver_id": approver_id, "reason_digest": reason_digest,
            "report_digest": report_digest, "approved_at": timestamp,
        }
        record = {
            **payload, "adjustment_digest": canonical_digest(payload),
            "priority_changed_automatically": False,
        }
        self._priority_overrides[session_id][action] = value
        self._priority_review_history[session_id].append(record)
        return dict(record)


    @classmethod
    def from_snapshot(
        cls,
        snapshot: dict[str, Any],
        *,
        evidence_verifier: Callable[[dict[str, Any]], bool] | None,
        approval_validator: Callable[[dict[str, Any]], bool] | None = None,
    ) -> ResearchLearningLedger:
        """Restore verified evidence; approval activation requires an external authority."""
        if not isinstance(snapshot, dict) or snapshot.get("schema") != SCHEMA:
            raise ValueError("unsupported research-learning snapshot schema")
        required = {
            "schema", "forecasts", "outcomes", "priority_overrides",
            "priority_review_history",
        }
        if set(snapshot) != required:
            raise ValueError("learning snapshot has missing or unknown fields")
        if not isinstance(snapshot["forecasts"], list) or not isinstance(snapshot["outcomes"], list):
            raise TypeError("learning snapshot forecasts/outcomes must be lists")
        if not isinstance(snapshot["priority_overrides"], dict) or not isinstance(
            snapshot["priority_review_history"], dict
        ):
            raise TypeError("learning approval state must be mappings")

        ledger = cls(evidence_verifier=evidence_verifier)
        for raw in snapshot["forecasts"]:
            if not isinstance(raw, dict):
                raise TypeError("forecast snapshot entry must be an object")
            fields = set(ResearchForecast.__dataclass_fields__)
            if set(raw) != fields:
                raise ValueError("forecast snapshot fields do not match schema")
            payload = {key: value for key, value in raw.items() if key != "forecast_digest"}
            if raw["forecast_id"] in ledger._forecasts:
                raise ValueError("duplicate forecast id in snapshot")
            if not hmac.compare_digest(canonical_digest(payload), raw["forecast_digest"]):
                raise ValueError("forecast digest mismatch during restore")
            # Reuse registration validation, then require byte-for-byte canonical equality.
            registered = ledger.register_forecast(**payload)
            if canonical_digest(registered) != canonical_digest(raw):
                raise ValueError("forecast normalization mismatch during restore")

        seen_outcome_ids: set[str] = set()
        for raw in snapshot["outcomes"]:
            if not isinstance(raw, dict):
                raise TypeError("outcome snapshot entry must be an object")
            fields = set(ResearchOutcome.__dataclass_fields__)
            if set(raw) != fields:
                raise ValueError("outcome snapshot fields do not match schema")
            if raw["outcome_id"] in seen_outcome_ids:
                raise ValueError("duplicate outcome id in snapshot")
            seen_outcome_ids.add(raw["outcome_id"])
            forecast = ledger._forecasts.get(raw["forecast_id"])
            if forecast is None or raw["forecast_id"] in ledger._outcomes:
                raise ValueError("outcome has missing or duplicate forecast")
            for name in ("outcome_id", "evidence_ref", "evidence_source_id"):
                if not isinstance(raw.get(name), str) or not raw[name].strip():
                    raise ValueError(f"invalid {name} in outcome snapshot")
            _finite_number(raw["actual_cost"], "actual_cost")
            _finite_number(raw["observed_at"], "observed_at")
            for name in ("actual_information_gain", "actual_uncertainty_reduction"):
                if raw[name] is not None:
                    _finite_number(raw[name], name, maximum=1.0)
            evidence_payload = raw["evidence_payload"]
            evidence_digest = canonical_digest(evidence_payload)
            if not hmac.compare_digest(evidence_digest, raw["evidence_digest"]):
                raise ValueError("retained evidence digest mismatch during restore")
            if raw["observed_at"] < forecast.forecasted_at:
                raise ValueError("outcome timestamp precedes forecast during restore")
            if raw["status"] in SCORED_OUTCOMES and (
                raw["actual_information_gain"] is None
                or raw["actual_uncertainty_reduction"] is None
            ):
                raise ValueError("scored outcome lacks measured information fields")
            if raw["status"] not in OUTCOME_STATUSES:
                raise ValueError("unsupported outcome status during restore")
            outcome_payload = {
                key: value for key, value in raw.items()
                if key not in {"outcome_digest", "evidence_verified", "evidence_verification_status"}
            }
            outcome_payload["evidence_payload"] = json.loads(_canonical(evidence_payload))
            verification_status = "NO_VERIFIER"
            if evidence_verifier is not None:
                request = {
                    "schema": "imia.research-outcome-evidence-verification.v1",
                    "forecast": asdict(forecast),
                    "outcome": {key: value for key, value in outcome_payload.items()
                                if key != "evidence_payload"},
                    "evidence_payload": json.loads(_canonical(evidence_payload)),
                }
                try:
                    verified = evidence_verifier(request)
                except Exception:  # noqa: BLE001 - verifier failure is fail-closed
                    verification_status = "VERIFIER_ERROR"
                else:
                    verification_status = "VERIFIED" if verified is True else "REJECTED"
            if not hmac.compare_digest(canonical_digest(outcome_payload), raw["outcome_digest"]):
                raise ValueError("outcome digest mismatch during restore")
            normalized = {
                **outcome_payload,
                "evidence_verified": verification_status == "VERIFIED",
                "evidence_verification_status": verification_status,
            }
            restored = ResearchOutcome(**normalized, outcome_digest=raw["outcome_digest"])
            ledger._outcomes[restored.forecast_id] = restored

        history = snapshot["priority_review_history"]
        overrides = snapshot["priority_overrides"]
        if set(history) != set(overrides):
            raise ValueError("priority override/history session sets differ")
        for session_id, records in history.items():
            if not isinstance(session_id, str) or not session_id.strip() or not isinstance(records, list):
                raise ValueError("invalid priority review history")
            current: dict[str, float] = {}
            for record in records:
                if not isinstance(record, dict):
                    raise TypeError("priority review entry must be an object")
                payload = {key: value for key, value in record.items()
                           if key not in {"adjustment_digest", "priority_changed_automatically"}}
                if record.get("priority_changed_automatically") is not False:
                    raise ValueError("automatic priority changes are not restorable")
                if not hmac.compare_digest(canonical_digest(payload), record.get("adjustment_digest", "")):
                    raise ValueError("priority adjustment digest mismatch")
                action = payload.get("action")
                previous = _finite_number(payload.get("previous_adjustment"), "previous_adjustment",
                                          minimum=-0.25, maximum=0.25)
                value = _finite_number(payload.get("new_adjustment"), "new_adjustment",
                                       minimum=-0.25, maximum=0.25)
                if not isinstance(action, str) or not action.strip() or current.get(action, 0.0) != previous:
                    raise ValueError("priority review history is discontinuous")
                if approval_validator is None:
                    raise ValueError("approval authority required to restore priority overrides")
                try:
                    approved = approval_validator(dict(record))
                except Exception as exc:
                    raise ValueError("approval authority validation failed") from exc
                if approved is not True:
                    raise ValueError("priority approval is stale, consumed, revoked, or invalid")
                current[action] = value
                ledger._priority_review_history[session_id].append(dict(record))
            raw_overrides = overrides[session_id]
            if not isinstance(raw_overrides, dict) or set(raw_overrides) != set(current):
                raise ValueError("priority overrides do not match approved review history")
            normalized_overrides = {
                action: _finite_number(value, "priority_override", minimum=-0.25, maximum=0.25)
                for action, value in raw_overrides.items()
            }
            if normalized_overrides != current:
                raise ValueError("priority overrides disagree with approved review history")
            ledger._priority_overrides[session_id].update(normalized_overrides)
        return ledger

    @_synchronized
    def snapshot(self) -> dict[str, Any]:
        return {
            "schema": SCHEMA,
            "forecasts": [asdict(self._forecasts[key]) for key in sorted(self._forecasts)],
            "outcomes": [asdict(self._outcomes[key]) for key in sorted(self._outcomes)],
            "priority_overrides": {
                session_id: dict(values)
                for session_id, values in sorted(self._priority_overrides.items())
            },
            "priority_review_history": {
                session_id: [dict(item) for item in values]
                for session_id, values in sorted(self._priority_review_history.items())
            },
        }


def _mean(values: list[float]) -> float | None:
    return round(sum(values) / len(values), 12) if values else None


