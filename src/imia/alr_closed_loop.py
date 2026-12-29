"""Closed-loop, simulation-only autonomous research orchestration for IMIA-ALR Ω.

All values produced by this module are synthetic. It does not dispatch to
physical instruments, actuators, robots, or external laboratory services.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from hashlib import sha256
import json
import math
from typing import Any, Mapping, Sequence

from imia.alr import validate_experiment_spec
from imia.alr_assurance import (
    ExecutionStateMachine,
    MonitorPolicy,
    SensorReading,
    evaluate_monitoring_reading,
    validate_adapter_contract,
)

SIMULATION_SCHEMA = "imia.alr-closed-loop/1.0"


def _canonical(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False, ensure_ascii=False)


def _digest(value: Any) -> str:
    return sha256(_canonical(value).encode("utf-8")).hexdigest()


@dataclass
class InstrumentSimulator:
    """Deterministic synthetic instrument; emergency_stop only changes local state."""

    adapter_id: str = "imia-deterministic-instrument-simulator"
    adapter_version: str = "1.0"
    execution_mode: str = "simulation"
    stopped: bool = False
    execution_count: int = 0

    def health_check(self) -> bool:
        return not self.stopped

    def emergency_stop(self) -> None:
        self.stopped = True

    def reset_simulation(self) -> None:
        self.stopped = False

    def execute(self, specification: Mapping[str, Any]) -> Mapping[str, Any]:
        if self.stopped:
            raise RuntimeError("simulated instrument is stopped")
        errors = validate_experiment_spec(specification)
        if errors:
            raise ValueError("invalid experiment specification: " + "; ".join(errors))
        simulation = specification.get("constraints", {}).get("simulation", {})
        if not isinstance(simulation, Mapping):
            raise ValueError("constraints.simulation must be an object")
        parameter_name = simulation.get("parameter_name", "setting")
        parameters = simulation.get("parameters", {})
        if not isinstance(parameters, Mapping):
            raise ValueError("simulation.parameters must be an object")
        parameter_value = parameters.get(parameter_name, 0.0)
        if (isinstance(parameter_value, bool) or not isinstance(parameter_value, (int, float))
                or not math.isfinite(parameter_value)):
            raise ValueError("simulation parameter must be finite numeric data")
        models = simulation.get("models", {})
        if not isinstance(models, Mapping):
            raise ValueError("simulation.models must be an object")

        measurements = []
        for item in specification["measurements"]:
            name = item["name"]
            model = models.get(name, {})
            if not isinstance(model, Mapping):
                raise ValueError(f"simulation model for {name} must be an object")
            base = model.get("base", 0.0)
            slope = model.get("slope", 1.0)
            noise = model.get("noise", 0.0)
            for label, number in (("base", base), ("slope", slope), ("noise", noise)):
                if (isinstance(number, bool) or not isinstance(number, (int, float))
                        or not math.isfinite(number) or (label == "noise" and number < 0)):
                    raise ValueError(f"simulation model {name}.{label} must be finite; noise non-negative")
            seed = f"{specification['experiment_id']}|{name}|{parameter_value}"
            fraction = int(sha256(seed.encode()).hexdigest()[:8], 16) / 0xFFFFFFFF
            synthetic_noise = (2.0 * fraction - 1.0) * noise
            value = float(base + slope * parameter_value + synthetic_noise)
            measurements.append({
                "measurement_id": f"sim-{sha256(seed.encode()).hexdigest()[:16]}",
                "sample_id": specification["sample_ids"][0],
                "instrument_id": self.adapter_id,
                "name": name,
                "value": value,
                "unit": item["unit"],
                "uncertainty": float(noise),
                "synthetic": True,
                "status": "SYNTHETIC_SIMULATION_ONLY",
            })
        self.execution_count += 1
        return {
            "schema": SIMULATION_SCHEMA,
            "experiment_id": specification["experiment_id"],
            "execution_mode": "simulation",
            "synthetic": True,
            "parameter_name": parameter_name,
            "parameter_value": float(parameter_value),
            "measurements": measurements,
        }


@dataclass(frozen=True)
class CandidateExperiment:
    specification: Mapping[str, Any]
    expected_information_gain: float
    discovery_value: float = 0.0
    cost: float = 0.0
    risk: float = 0.0
    feasible: bool = True

    @property
    def experiment_id(self) -> str:
        return str(self.specification.get("experiment_id", ""))


@dataclass(frozen=True)
class SelectionPolicy:
    discovery_weight: float = 1.0
    cost_weight: float = 0.0
    risk_weight: float = 0.0
    max_cost: float = math.inf
    max_risk: float = 1.0
    feedback_metric: str | None = None
    feedback_weight: float = 0.25


def rank_candidates(
    candidates: Sequence[CandidateExperiment],
    policy: SelectionPolicy = SelectionPolicy(),
) -> dict[str, Any]:
    """Rank caller-modelled candidates; this is not an autonomous truth estimator."""
    weights = (policy.discovery_weight, policy.cost_weight, policy.risk_weight,
               policy.feedback_weight)
    limits = (policy.max_cost, policy.max_risk)
    if any(not math.isfinite(x) or x < 0 for x in weights):
        raise ValueError("selection weights must be finite and non-negative")
    if any(math.isnan(x) or x < 0 for x in limits):
        raise ValueError("selection limits must be non-negative and not NaN")
    accepted, rejected = [], []
    seen: set[str] = set()
    for candidate in candidates:
        errors = validate_experiment_spec(candidate.specification)
        if errors:
            raise ValueError(f"{candidate.experiment_id}: " + "; ".join(errors))
        if not candidate.experiment_id or candidate.experiment_id in seen:
            raise ValueError("candidate experiment IDs must be unique and non-empty")
        seen.add(candidate.experiment_id)
        values = (candidate.expected_information_gain, candidate.discovery_value,
                  candidate.cost, candidate.risk)
        if any(isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v)
               for v in values):
            raise ValueError(f"{candidate.experiment_id}: scores, cost and risk must be finite")
        if candidate.expected_information_gain < 0 or candidate.discovery_value < 0:
            raise ValueError("information gain and discovery value must be non-negative")
        if candidate.cost < 0 or candidate.risk < 0:
            raise ValueError("cost and risk must be non-negative")
        if (not candidate.feasible or candidate.cost > policy.max_cost
                or candidate.risk > policy.max_risk):
            rejected.append({"experiment_id": candidate.experiment_id,
                             "reason": "infeasible_or_policy_limit"})
            continue
        score = (candidate.expected_information_gain
                 + policy.discovery_weight * candidate.discovery_value
                 - policy.cost_weight * candidate.cost
                 - policy.risk_weight * candidate.risk)
        accepted.append({"experiment_id": candidate.experiment_id, "score": score,
                         "specification": dict(candidate.specification)})
    accepted.sort(key=lambda row: (-row["score"], row["experiment_id"]))
    return {
        "ranking": accepted,
        "rejected": rejected,
        "selected_experiment_id": accepted[0]["experiment_id"] if accepted else None,
        "model_inputs_are_caller_supplied": True,
    }


@dataclass(frozen=True)
class AnomalyPolicy:
    limits: Mapping[str, tuple[float | None, float | None]] = field(default_factory=dict)
    max_reading_age_seconds: float = 300.0


def detect_anomalies(
    measurements: Sequence[Mapping[str, Any]],
    policy: AnomalyPolicy,
) -> list[dict[str, Any]]:
    """Fail-closed range/finiteness checks over synthetic readings."""
    anomalies: list[dict[str, Any]] = []
    for item in measurements:
        name, value = item.get("name"), item.get("value")
        reasons = []
        if (isinstance(value, bool) or not isinstance(value, (int, float))
                or not math.isfinite(value)):
            reasons.append("NONFINITE_OR_MISSING_VALUE")
        bounds = policy.limits.get(name)
        if bounds is not None:
            if (not isinstance(bounds, (tuple, list)) or len(bounds) != 2
                    or any(x is not None and (
                        isinstance(x, bool) or not isinstance(x, (int, float))
                        or not math.isfinite(x)) for x in bounds)):
                reasons.append("INVALID_LIMIT_CONFIGURATION")
            elif not reasons:
                low, high = bounds
                if low is not None and value < low:
                    reasons.append("BELOW_CONFIGURED_LIMIT")
                if high is not None and value > high:
                    reasons.append("ABOVE_CONFIGURED_LIMIT")
        if reasons:
            anomalies.append({"measurement_id": item.get("measurement_id"),
                              "metric": name, "reasons": reasons})
    return anomalies


def _predict_metric(specification: Mapping[str, Any], metric: str) -> float | None:
    """Read a caller-declared linear simulator prediction for adaptive ranking."""
    simulation = specification.get("constraints", {}).get("simulation", {})
    if not isinstance(simulation, Mapping):
        return None
    parameter_name = simulation.get("parameter_name", "setting")
    parameters = simulation.get("parameters", {})
    models = simulation.get("models", {})
    if not isinstance(parameters, Mapping) or not isinstance(models, Mapping):
        return None
    model = models.get(metric, {})
    if not isinstance(model, Mapping):
        return None
    parameter = parameters.get(parameter_name, 0.0)
    base, slope = model.get("base", 0.0), model.get("slope", 1.0)
    values = (parameter, base, slope)
    if any(isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v)
           for v in values):
        return None
    return float(base + slope * parameter)


def replay_simulation(
    specification: Mapping[str, Any],
    expected_result: Mapping[str, Any],
) -> dict[str, Any]:
    """Re-execute on a fresh simulator and compare canonical synthetic outputs."""
    replay = InstrumentSimulator().execute(specification)
    expected = dict(expected_result)
    try:
        matches = _digest(replay) == _digest(expected)
    except (TypeError, ValueError):
        matches = False
    return {
        "reproduced": matches,
        "replay_digest": _digest(replay),
        "expected_digest": _digest(expected) if _is_canonical(expected) else None,
        "execution_mode": "simulation",
        "independent_process": False,
        "limitations": ["Replay uses the same implementation and model family.",
                        "This is deterministic software replay, not independent scientific replication."],
    }


def _is_canonical(value: Any) -> bool:
    try:
        _canonical(value)
        return True
    except (TypeError, ValueError):
        return False


@dataclass
class ClosedLoopResearchEngine:
    """Bounded simulation-only loop with monitor stop, replay, and claim gating."""

    adapter: InstrumentSimulator = field(default_factory=InstrumentSimulator)
    anomaly_policy: AnomalyPolicy = field(default_factory=AnomalyPolicy)
    max_iterations: int = 3

    def run(
        self,
        candidates: Sequence[CandidateExperiment],
        *,
        selection_policy: SelectionPolicy = SelectionPolicy(),
    ) -> dict[str, Any]:
        if isinstance(self.max_iterations, bool) or not isinstance(self.max_iterations, int) or self.max_iterations < 1:
            raise ValueError("max_iterations must be a positive integer")
        contract = validate_adapter_contract(self.adapter)
        if not contract["conformant"] or contract["execution_mode"] != "simulation":
            raise ValueError("only a conformant simulation adapter is permitted")
        if not self.adapter.health_check():
            raise RuntimeError("simulated adapter health check failed")
        machine = ExecutionStateMachine("alr-closed-loop")
        machine.transition("PREFLIGHT", reason="static simulator contract checked", actor="controller")
        machine.transition("READY", reason="simulation-only execution mode confirmed", actor="controller")
        ranking = rank_candidates(candidates, selection_policy)
        if not ranking["ranking"]:
            machine.transition("ABORTED", reason="no eligible candidates", actor="selector")
            return {"status": "NO_ELIGIBLE_CANDIDATES", "ranking": ranking,
                    "iterations": [], "ledger": machine.events}

        machine.transition("RUNNING", reason="bounded simulation loop started", actor="controller")
        iterations = []
        remaining = {row["experiment_id"]: row for row in ranking["ranking"]}
        observed_feedback: dict[str, float] = {}
        for index in range(min(self.max_iterations, len(remaining))):
            def adaptive_score(row: Mapping[str, Any]) -> float:
                score = float(row["score"])
                metric = selection_policy.feedback_metric
                if metric and metric in observed_feedback:
                    predicted = _predict_metric(row["specification"], metric)
                    if predicted is not None:
                        score += selection_policy.feedback_weight * abs(
                            predicted - observed_feedback[metric]
                        )
                return score

            selected = max(
                remaining.values(),
                key=lambda row: (adaptive_score(row), row["experiment_id"]),
                default=None,
            )
            if selected is None:
                break
            spec = selected["specification"]
            raw = self.adapter.execute(spec)
            anomalies = detect_anomalies(raw["measurements"], self.anomaly_policy)
            replay = replay_simulation(spec, raw)
            monitor_results = []
            for measurement in raw["measurements"]:
                # Synthetic measurements are checked against configured limits.
                bounds = self.anomaly_policy.limits
                reading = SensorReading(
                    sensor_id=str(measurement["instrument_id"]),
                    metric=str(measurement["name"]),
                    value=measurement["value"],
                    unit=str(measurement["unit"]),
                    captured_at=datetime.now(timezone.utc).isoformat(),
                    interlock_state="clear",
                )
                monitor_results.append(evaluate_monitoring_reading(
                    reading, MonitorPolicy(self.anomaly_policy.max_reading_age_seconds, bounds),
                ))
            stopped = bool(anomalies) or any(x["status"] == "STOP_REQUIRED" for x in monitor_results)
            iterations.append({
                "iteration": index + 1,
                "experiment_id": selected["experiment_id"],
                "selection_score": selected["score"],
                "adaptive_selection_score": adaptive_score(selected),
                "feedback_used": dict(observed_feedback),
                "execution_mode": "simulation",
                "synthetic": True,
                "result": raw,
                "anomalies": anomalies,
                "monitoring": monitor_results,
                "replay": replay,
                "disposition": "SUSPENDED" if stopped else "COMPLETED_SIMULATION",
            })
            if selection_policy.feedback_metric:
                for measurement in raw["measurements"]:
                    if measurement["name"] == selection_policy.feedback_metric:
                        observed_feedback[selection_policy.feedback_metric] = float(
                            measurement["value"]
                        )
            del remaining[selected["experiment_id"]]
            if stopped:
                self.adapter.emergency_stop()
                machine.transition("PAUSED", reason="anomaly or monitoring fault", actor="monitor")
                machine.transition("ABORTED", reason="fail-closed simulation suspension", actor="controller")
                break
        if machine.state == "RUNNING":
            machine.transition("COMPLETED", reason="bounded simulation iterations completed", actor="controller")
        all_reproduced = bool(iterations) and all(x["replay"]["reproduced"] for x in iterations)
        no_anomalies = bool(iterations) and all(not x["anomalies"] for x in iterations)
        eligible = (machine.state == "COMPLETED" and all_reproduced and no_anomalies
                    and all(x["result"]["measurements"] for x in iterations))
        return {
            "schema": SIMULATION_SCHEMA,
            "status": "ELIGIBLE_FOR_HUMAN_REVIEW" if eligible else "INCONCLUSIVE_OR_SUSPENDED",
            "execution_mode": "simulation",
            "synthetic": True,
            "ranking": ranking,
            "iterations": iterations,
            "reproduction_passed": all_reproduced,
            "anomaly_free": no_anomalies,
            "claim_gate": {
                "status": "ELIGIBLE_FOR_HUMAN_REVIEW" if eligible else "NOT_ELIGIBLE",
                "scientific_claim_promoted": False,
                "reason": "Software checks passed; independent scientific review and real evidence remain required."
                         if eligible else "At least one software gate failed or execution was suspended.",
            },
            "ledger": machine.events,
            "ledger_verification": machine.verify_ledger(),
            "limitations": [
                "All measurements are deterministic synthetic simulation outputs.",
                "No physical instrument, actuator, robot, or laboratory was contacted.",
                "Selection scores and anomaly limits are caller-supplied assumptions.",
                "Replay is not independent scientific replication.",
                "Eligibility means human review may proceed; it is not a scientific conclusion.",
            ],
        }
