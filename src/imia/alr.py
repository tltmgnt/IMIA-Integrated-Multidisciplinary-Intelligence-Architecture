"""IMIA-ALR Ω: governed autonomous research planning and lab execution boundary.

The initial implementation supports validated experiment specifications,
model-based experiment ranking, deterministic simulated execution, and an
explicit authorization contract for optional external physical adapters.
No physical instrument adapter is bundled.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from hashlib import sha256
import json
import math
from typing import Any, Mapping, Protocol, Sequence

from imia.active_learning import ExperimentCandidate, rank_experiments

SCHEMA = "imia.alr-research-plan/1.0"
SPEC_SCHEMA = "imia.alr-experiment/1.0"
RECORD_SCHEMA = "imia.alr-execution-record/1.0"


def _canonical(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def _digest(value: Any) -> str:
    return sha256(_canonical(value).encode("utf-8")).hexdigest()


def _nonempty(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


@dataclass(frozen=True)
class HumanAuthorization:
    """A caller-provided authorization assertion, not a cryptographic identity."""

    authorization_id: str
    approved_by: str
    experiment_id: str
    approved_at: str
    expires_at: str
    scope: str


class LaboratoryAdapter(Protocol):
    """Minimal adapter contract. Implementations own hardware-specific safety."""

    execution_mode: str

    def execute(self, specification: Mapping[str, Any]) -> Mapping[str, Any]:
        """Execute exactly the supplied, validated specification."""


@dataclass(frozen=True)
class SimulatedLabAdapter:
    """Deterministic simulator; outputs are synthetic, never physical measurements."""

    outcome: str = "simulated_observation"

    execution_mode: str = "simulation"

    def execute(self, specification: Mapping[str, Any]) -> Mapping[str, Any]:
        if not _nonempty(self.outcome):
            raise ValueError("simulator outcome must be a non-empty string")
        return {
            "execution_mode": "simulation",
            "outcome": self.outcome,
            "synthetic": True,
            "experiment_id": specification["experiment_id"],
            "sample_ids": list(specification["sample_ids"]),
            "measurements": [
                {"name": item["name"], "unit": item["unit"], "value": None,
                 "status": "NOT_MEASURED_IN_SIMULATION"}
                for item in specification["measurements"]
            ],
        }


def validate_experiment_spec(specification: Mapping[str, Any]) -> list[str]:
    """Validate the hardware-independent ULER-style experiment contract."""
    errors: list[str] = []
    if not isinstance(specification, Mapping):
        return ["specification must be a mapping"]
    if specification.get("schema") != SPEC_SCHEMA:
        errors.append(f"schema must equal {SPEC_SCHEMA}")
    for field in ("experiment_id", "title", "objective"):
        if not _nonempty(specification.get(field)):
            errors.append(f"{field} must be a non-empty string")
    samples = specification.get("sample_ids")
    if (not isinstance(samples, list) or not samples
            or any(not _nonempty(item) for item in samples)
            or len(samples) != len(set(samples))):
        errors.append("sample_ids must be a non-empty list of unique non-empty strings")
    instruments = specification.get("instruments")
    if (not isinstance(instruments, list) or
            any(not _nonempty(item) for item in instruments)):
        errors.append("instruments must be a list of non-empty instrument identifiers")
    protocol = specification.get("protocol")
    if not isinstance(protocol, list) or not protocol:
        errors.append("protocol must be a non-empty ordered list")
    else:
        for index, step in enumerate(protocol):
            if not isinstance(step, Mapping) or not _nonempty(step.get("action")):
                errors.append(f"protocol step {index} must declare a non-empty action")
    measurements = specification.get("measurements")
    if not isinstance(measurements, list) or not measurements:
        errors.append("measurements must be a non-empty list")
    else:
        names: set[str] = set()
        for index, measurement in enumerate(measurements):
            if not isinstance(measurement, Mapping):
                errors.append(f"measurement {index} must be an object")
                continue
            name, unit = measurement.get("name"), measurement.get("unit")
            if not _nonempty(name) or not _nonempty(unit):
                errors.append(f"measurement {index} requires non-empty name and unit")
            elif name in names:
                errors.append(f"measurement name {name!r} must be unique")
            else:
                names.add(name)
    safety = specification.get("safety")
    if not isinstance(safety, Mapping):
        errors.append("safety must be an object")
    else:
        if safety.get("review_status") not in {"not_reviewed", "approved", "rejected"}:
            errors.append("safety.review_status must be not_reviewed, approved, or rejected")
        if not isinstance(safety.get("hazards"), list):
            errors.append("safety.hazards must be a list")
        if type(safety.get("human_supervision_required")) is not bool:
            errors.append("safety.human_supervision_required must be boolean")
    risk = specification.get("risk_level")
    if risk not in {"low", "moderate", "high", "prohibited"}:
        errors.append("risk_level must be low, moderate, high, or prohibited")
    constraints = specification.get("constraints", {})
    if not isinstance(constraints, Mapping):
        errors.append("constraints must be an object")
    return errors


def build_experiment_spec(
    *,
    experiment_id: str,
    title: str,
    objective: str,
    sample_ids: Sequence[str],
    instruments: Sequence[str],
    protocol: Sequence[Mapping[str, Any]],
    measurements: Sequence[Mapping[str, str]],
    hazards: Sequence[str] = (),
    risk_level: str = "low",
    human_supervision_required: bool = True,
    constraints: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Build and validate a portable experiment specification."""
    spec = {
        "schema": SPEC_SCHEMA,
        "experiment_id": experiment_id,
        "title": title,
        "objective": objective,
        "sample_ids": list(sample_ids),
        "instruments": list(instruments),
        "protocol": [dict(step) for step in protocol],
        "measurements": [dict(item) for item in measurements],
        "safety": {
            "review_status": "not_reviewed",
            "hazards": list(hazards),
            "human_supervision_required": human_supervision_required,
        },
        "risk_level": risk_level,
        "constraints": dict(constraints or {}),
    }
    errors = validate_experiment_spec(spec)
    if errors:
        raise ValueError("; ".join(errors))
    return spec


def plan_research_cycle(
    *,
    research_question: str,
    hypotheses: Sequence[Mapping[str, Any]],
    experiments: Sequence[Mapping[str, Any]],
    cost_weight: float = 0.0,
    risk_weight: float = 0.0,
    max_cost: float = math.inf,
    max_risk: float = 1.0,
) -> dict[str, Any]:
    """Rank candidate experiments; this function never executes a laboratory action."""
    if not _nonempty(research_question):
        raise ValueError("research_question must be a non-empty string")
    if not hypotheses:
        raise ValueError("at least one competing hypothesis is required")
    hypothesis_ids: set[str] = set()
    priors: dict[str, float] = {}
    for hypothesis in hypotheses:
        if not isinstance(hypothesis, Mapping):
            raise TypeError("hypotheses must contain mappings")
        identifier = hypothesis.get("hypothesis_id")
        prior = hypothesis.get("prior")
        if not _nonempty(identifier) or identifier in hypothesis_ids:
            raise ValueError("hypothesis_id values must be unique non-empty strings")
        if (isinstance(prior, bool) or not isinstance(prior, (int, float))
                or not math.isfinite(prior) or not 0 <= prior <= 1):
            raise ValueError(f"{identifier}: prior must be finite and in [0, 1]")
        hypothesis_ids.add(identifier)
        priors[identifier] = float(prior)
    candidates: list[ExperimentCandidate] = []
    specs: dict[str, dict[str, Any]] = {}
    for item in experiments:
        if not isinstance(item, Mapping):
            raise TypeError("experiments must contain mappings")
        spec = dict(item.get("specification", {}))
        errors = validate_experiment_spec(spec)
        if errors:
            raise ValueError(f"invalid experiment specification: {'; '.join(errors)}")
        identifier = spec["experiment_id"]
        if identifier in specs:
            raise ValueError(f"duplicate experiment_id: {identifier}")
        specs[identifier] = spec
        candidates.append(ExperimentCandidate(
            experiment_id=identifier,
            likelihoods=item.get("likelihoods", {}),
            cost=item.get("cost", 0.0),
            risk=item.get("risk", 0.0),
            feasible=item.get("feasible", True),
        ))
    ranking = rank_experiments(
        priors, candidates, cost_weight=cost_weight, risk_weight=risk_weight,
        max_cost=max_cost, max_risk=max_risk,
    )
    recommendations = []
    for result in ranking["recommendations"]:
        recommendations.append({
            **result,
            "specification": specs[result["experiment_id"]],
        })
    plan = {
        "schema": SCHEMA,
        "research_question": research_question,
        "hypotheses": [dict(item) for item in hypotheses],
        "recommendations": recommendations,
        "rejected": ranking["rejected"],
        "selected_experiment_id": ranking["selected_experiment_id"],
        "execution_status": "NOT_EXECUTED",
        "physical_execution_authorized": False,
        "assumptions": ranking["model_assumptions"],
        "limitations": [
            "Priors and likelihoods are caller-supplied model inputs.",
            "Expected information gain is conditional on those inputs.",
            "A recommendation is not evidence that an experiment is safe, feasible, or scientifically valid.",
            "Physical execution requires independent safety review and explicit human authorization.",
        ],
    }
    plan["plan_digest"] = _digest(plan)
    return plan


def _parse_utc(value: str, field: str) -> datetime:
    if not _nonempty(value):
        raise ValueError(f"{field} must be a non-empty ISO-8601 timestamp")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError(f"{field} must be an ISO-8601 timestamp") from exc
    if parsed.tzinfo is None:
        raise ValueError(f"{field} must include a timezone")
    return parsed.astimezone(timezone.utc)


def validate_physical_authorization(
    authorization: HumanAuthorization | None,
    specification: Mapping[str, Any],
    *,
    now: datetime | None = None,
) -> list[str]:
    """Fail-closed authorization check for an externally supplied physical adapter."""
    errors: list[str] = []
    if authorization is None:
        return ["physical execution requires an explicit HumanAuthorization"]
    for field in ("authorization_id", "approved_by", "experiment_id", "scope"):
        if not _nonempty(getattr(authorization, field, None)):
            errors.append(f"authorization.{field} is required")
    if authorization.experiment_id != specification.get("experiment_id"):
        errors.append("authorization experiment_id does not match the specification")
    if authorization.scope != "physical_lab_execution":
        errors.append("authorization scope must be physical_lab_execution")
    try:
        approved_at = _parse_utc(authorization.approved_at, "approved_at")
        expires_at = _parse_utc(authorization.expires_at, "expires_at")
        current = now or datetime.now(timezone.utc)
        if current.tzinfo is None:
            raise ValueError("now must be timezone-aware")
        if expires_at <= approved_at:
            errors.append("authorization expiry must follow approval time")
        if approved_at > current.astimezone(timezone.utc):
            errors.append("authorization approval time is in the future")
        if expires_at <= current.astimezone(timezone.utc):
            errors.append("authorization has expired")
    except ValueError as exc:
        errors.append(str(exc))
    safety = specification.get("safety", {})
    if safety.get("review_status") != "approved":
        errors.append("physical execution requires safety.review_status='approved'")
    if specification.get("risk_level") in {"high", "prohibited"}:
        errors.append("high-risk and prohibited experiments are blocked by this adapter contract")
    return errors


def execute_experiment(
    specification: Mapping[str, Any],
    adapter: LaboratoryAdapter,
    *,
    authorization: HumanAuthorization | None = None,
    now: datetime | None = None,
) -> dict[str, Any]:
    """Execute through a supplied adapter, preserving simulation/physical boundaries."""
    errors = validate_experiment_spec(specification)
    if errors:
        raise ValueError("invalid experiment specification: " + "; ".join(errors))
    mode = getattr(adapter, "execution_mode", None)
    if mode == "simulation":
        output = adapter.execute(specification)
    elif mode == "physical":
        errors = validate_physical_authorization(authorization, specification, now=now)
        if errors:
            raise PermissionError("; ".join(errors))
        output = adapter.execute(specification)
    else:
        raise ValueError("adapter.execution_mode must be 'simulation' or 'physical'")
    if not isinstance(output, Mapping):
        raise TypeError("laboratory adapter must return a mapping")
    result = dict(output)
    if result.get("experiment_id") != specification["experiment_id"]:
        raise ValueError("adapter result experiment_id does not match the specification")
    if mode == "simulation":
        result["synthetic"] = True
        result["execution_mode"] = "simulation"
    else:
        result["execution_mode"] = "physical"
        result["authorization_id"] = authorization.authorization_id
    record = {
        "schema": RECORD_SCHEMA,
        "recorded_at": datetime.now(timezone.utc).isoformat(),
        "experiment_specification": dict(specification),
        "experiment_specification_digest": _digest(specification),
        "adapter_mode": mode,
        "adapter_result": result,
        "authorization_id": authorization.authorization_id if mode == "physical" else None,
        "measurement_validation": "NOT_PERFORMED",
        "scientific_claim_status": "UNASSESSED",
    }
    record["record_digest"] = _digest(record)
    return record


def validate_execution_record(record: Mapping[str, Any]) -> dict[str, Any]:
    """Check internal record integrity; this does not authenticate a lab or operator."""
    if not isinstance(record, Mapping):
        return {"valid": False, "errors": ["record must be a mapping"]}
    payload = dict(record)
    claimed = payload.pop("record_digest", None)
    try:
        valid = isinstance(claimed, str) and _digest(payload) == claimed
    except (TypeError, ValueError):
        valid = False
    errors = [] if valid else ["execution record digest mismatch"]
    spec = record.get("experiment_specification")
    if not isinstance(spec, Mapping):
        errors.append("experiment specification is missing")
    else:
        errors.extend(validate_experiment_spec(spec))
        if _digest(spec) != record.get("experiment_specification_digest"):
            errors.append("experiment specification digest mismatch")
    return {"valid": not errors, "errors": errors}
