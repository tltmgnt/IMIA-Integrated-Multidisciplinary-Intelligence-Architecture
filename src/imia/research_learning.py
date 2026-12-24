"""Evidence-linked forecast evaluation and conservative research reprioritization."""
from __future__ import annotations

import hashlib
import hmac
import json
import math
from collections import defaultdict
from collections.abc import Callable, Mapping
from dataclasses import asdict, dataclass
from functools import wraps
from threading import RLock
from types import MappingProxyType
from typing import Any

SCHEMA = "imia.research-learning-ledger.v2"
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

    @property
    def evidence_verifier(self):
        return self._evidence_verifier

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
            "evidence_digest": evidence_digest, "observed_at": timestamp,
        }
        verification_status = "NO_VERIFIER"
        if self._evidence_verifier is not None:
            verification_request = {
                "schema": "imia.research-outcome-evidence-verification.v1",
                "forecast": asdict(forecast),
                "outcome": outcome_payload,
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
            **payload, outcome_digest=canonical_digest(payload),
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
        snapshot: Mapping[str, Any],
        *,
        evidence_verifier: Callable[[dict[str, Any]], bool] | None = None,
    ) -> "ResearchLearningLedger":
        """Restore retained records after validating their canonical digests.

        Historical evidence-verification decisions are preserved, not re-executed.
        Approval records themselves are never reconstructed by this ledger.
        """
        if not isinstance(snapshot, Mapping) or snapshot.get("schema") != SCHEMA:
            raise ValueError("unsupported research learning snapshot schema")
        forecasts = snapshot.get("forecasts")
        outcomes = snapshot.get("outcomes")
        overrides = snapshot.get("priority_overrides")
        history = snapshot.get("priority_review_history")
        if not isinstance(forecasts, list) or not isinstance(outcomes, list):
            raise ValueError("learning snapshot forecasts and outcomes must be lists")
        if not isinstance(overrides, Mapping) or not isinstance(history, Mapping):
            raise ValueError("learning snapshot priority state must be objects")
        ledger = cls(evidence_verifier=evidence_verifier)
        for item in forecasts:
            if not isinstance(item, Mapping):
                raise ValueError("learning forecast snapshot must be an object")
            record = dict(item)
            supplied_digest = record.pop("forecast_digest", None)
            if not isinstance(supplied_digest, str) or not hmac.compare_digest(
                canonical_digest(record), supplied_digest
            ):
                raise ValueError("learning forecast digest is invalid")
            forecast = ResearchForecast(**{**record, "forecast_digest": supplied_digest})
            if forecast.forecast_id in ledger._forecasts:
                raise ValueError("learning snapshot contains duplicate forecast IDs")
            if not forecast.session_id or not forecast.forecast_id:
                raise ValueError("learning snapshot contains an invalid forecast identity")
            ledger._forecasts[forecast.forecast_id] = forecast
        seen_outcome_ids: set[str] = set()
        for item in outcomes:
            if not isinstance(item, Mapping):
                raise ValueError("learning outcome snapshot must be an object")
            record = dict(item)
            supplied_digest = record.pop("outcome_digest", None)
            if not isinstance(supplied_digest, str) or not hmac.compare_digest(
                canonical_digest(record), supplied_digest
            ):
                raise ValueError("learning outcome digest is invalid")
            outcome = ResearchOutcome(**{**record, "outcome_digest": supplied_digest})
            if outcome.outcome_id in seen_outcome_ids:
                raise ValueError(
                    "learning snapshot contains duplicate outcome IDs"
                )
            if (
                outcome.forecast_id not in ledger._forecasts
                or outcome.forecast_id in ledger._outcomes
            ):
                raise ValueError("learning outcome references an unknown or completed forecast")
            if outcome.status not in OUTCOME_STATUSES:
                raise ValueError("learning outcome status is invalid")
            if type(outcome.evidence_verified) is not bool:
                raise ValueError("learning evidence verification flag is invalid")
            if outcome.evidence_verification_status not in {
                "NO_VERIFIER", "VERIFIED", "REJECTED", "VERIFIER_ERROR"
            }:
                raise ValueError("learning evidence verification status is invalid")
            if outcome.evidence_verified != (outcome.evidence_verification_status == "VERIFIED"):
                raise ValueError("learning evidence verification fields do not reconcile")
            seen_outcome_ids.add(outcome.outcome_id)
            ledger._outcomes[outcome.forecast_id] = outcome
        for session_id, actions in overrides.items():
            if (
                not isinstance(session_id, str) or not session_id.strip()
                or not isinstance(actions, Mapping)
            ):
                raise ValueError("learning priority override entry is invalid")
            for action, adjustment in actions.items():
                if not isinstance(action, str) or not action.strip():
                    raise ValueError("learning priority override action is invalid")
                ledger._priority_overrides[session_id][action] = _finite_number(
                    adjustment, "priority adjustment", minimum=-0.25, maximum=0.25
                )
        for session_id, records in history.items():
            if (
                not isinstance(session_id, str) or not session_id.strip()
                or not isinstance(records, list)
            ):
                raise ValueError("learning priority review history entry is invalid")
            for item in records:
                if not isinstance(item, Mapping):
                    raise ValueError("learning priority review record must be an object")
                record = dict(item)
                supplied_digest = record.pop("adjustment_digest", None)
                if record.get("session_id") != session_id or not isinstance(supplied_digest, str):
                    raise ValueError("learning priority review identity or digest is invalid")
                if not hmac.compare_digest(canonical_digest(record), supplied_digest):
                    raise ValueError("learning priority review digest is invalid")
                action = record.get("action")
                if not isinstance(action, str) or not action.strip():
                    raise ValueError("learning priority review action is invalid")
                _finite_number(record.get("new_adjustment"), "new_adjustment",
                               minimum=-0.25, maximum=0.25)
                ledger._priority_review_history[session_id].append({
                    **record, "adjustment_digest": supplied_digest,
                })
        for session_id, actions in ledger._priority_overrides.items():
            history_by_action = {
                record["action"]: record["new_adjustment"]
                for record in ledger._priority_review_history.get(session_id, [])
            }
            for action, adjustment in actions.items():
                if action not in history_by_action or abs(
                    float(history_by_action[action]) - float(adjustment)
                ) > 1e-12:
                    raise ValueError("priority override does not reconcile with review history")
        for session_id, records in ledger._priority_review_history.items():
            if session_id not in ledger._priority_overrides:
                raise ValueError("priority review history has no matching override state")
        return ledger

    @_synchronized
    def snapshot_for_session(self, session_id: str) -> dict[str, Any]:
        """Return only the learning records and review history owned by one session."""
        if not isinstance(session_id, str) or not session_id.strip():
            raise ValueError("session_id must be non-empty")
        forecasts = {
            key: value for key, value in self._forecasts.items()
            if value.session_id == session_id
        }
        forecast_ids = set(forecasts)
        return {
            "schema": SCHEMA,
            "forecasts": [asdict(forecasts[key]) for key in sorted(forecasts)],
            "outcomes": [
                asdict(self._outcomes[key])
                for key in sorted(self._outcomes) if key in forecast_ids
            ],
            "priority_overrides": (
                {session_id: dict(self._priority_overrides[session_id])}
                if session_id in self._priority_overrides else {}
            ),
            "priority_review_history": (
                {session_id: [dict(item) for item in self._priority_review_history[session_id]]}
                if session_id in self._priority_review_history else {}
            ),
        }

    @_synchronized
    def merge_session_snapshot(self, snapshot: Mapping[str, Any], session_id: str) -> None:
        """Merge a validated session ledger without discarding other live sessions."""
        incoming = type(self).from_snapshot(
            snapshot, evidence_verifier=self._evidence_verifier,
        )
        if any(item.session_id != session_id for item in incoming._forecasts.values()):
            raise ValueError("learning checkpoint contains forecasts for another session")
        for forecast_id, forecast in incoming._forecasts.items():
            existing = self._forecasts.get(forecast_id)
            if existing is not None and existing != forecast:
                raise ValueError("restored forecast conflicts with an existing ledger record")
        for forecast_id, outcome in incoming._outcomes.items():
            existing = self._outcomes.get(forecast_id)
            if existing is not None and existing != outcome:
                raise ValueError("restored outcome conflicts with an existing ledger record")
        incoming_overrides = incoming._priority_overrides.get(session_id, {})
        current_overrides = self._priority_overrides.get(session_id, {})
        if current_overrides and dict(current_overrides) != dict(incoming_overrides):
            raise ValueError("restored priority overrides conflict with existing session state")
        incoming_history = incoming._priority_review_history.get(session_id, [])
        current_history = self._priority_review_history.get(session_id, [])
        if current_history and list(current_history) != list(incoming_history):
            raise ValueError(
                "restored priority review history conflicts with existing session state"
            )
        self._forecasts.update(incoming._forecasts)
        self._outcomes.update(incoming._outcomes)
        if incoming_overrides:
            self._priority_overrides[session_id] = dict(incoming_overrides)
        if incoming_history:
            self._priority_review_history[session_id] = [dict(item) for item in incoming_history]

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


