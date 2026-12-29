"""Evidence packaging and adversarial integrity checks for IMIA-ALR Ω.

This module validates software artifacts and their declared provenance. It does
not authenticate sources, prove scientific truth, or certify physical evidence.
"""
from __future__ import annotations

from copy import deepcopy
from datetime import datetime, timezone
from hashlib import sha256
import json
import math
from typing import Any, Callable, Mapping

from imia.alr import validate_experiment_spec
from imia.alr_closed_loop import SIMULATION_SCHEMA

EVIDENCE_SCHEMA = "imia.alr-evidence-bundle/1.0"

_ALLOWED_TRANSITIONS = {
    "CREATED": {"PREFLIGHT", "ABORTED"},
    "PREFLIGHT": {"READY", "FAILED", "ABORTED"},
    "READY": {"RUNNING", "ABORTED"},
    "RUNNING": {"PAUSED", "COMPLETED", "FAILED", "ABORTED"},
    "PAUSED": {"RUNNING", "FAILED", "ABORTED"},
    "COMPLETED": set(),
    "FAILED": set(),
    "ABORTED": set(),
}


def _canonical(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def _digest(value: Any) -> str:
    return sha256(_canonical(value).encode("utf-8")).hexdigest()


def _finite_number(value: Any) -> bool:
    return (isinstance(value, (int, float)) and not isinstance(value, bool)
            and math.isfinite(value))


def _verify_ledger(events: Any) -> dict[str, Any]:
    errors: list[str] = []
    if not isinstance(events, list):
        return {"valid": False, "errors": ["ledger must be a list"], "state": None}
    previous = "GENESIS"
    expected_state = "CREATED"
    for index, event in enumerate(events, start=1):
        if not isinstance(event, Mapping):
            errors.append(f"event {index}: event must be an object")
            continue
        payload = dict(event)
        claimed = payload.pop("event_digest", None)
        try:
            actual = _digest(payload)
        except (TypeError, ValueError):
            actual = None
        if claimed != actual:
            errors.append(f"event {index}: digest mismatch")
        if event.get("sequence") != index:
            errors.append(f"event {index}: sequence mismatch")
        if event.get("previous_digest") != previous:
            errors.append(f"event {index}: previous digest mismatch")
        if (event.get("from") != expected_state
                or event.get("to") not in _ALLOWED_TRANSITIONS.get(expected_state, set())):
            errors.append(f"event {index}: invalid state chain")
        previous = claimed
        expected_state = event.get("to")
    return {"valid": not errors, "errors": errors, "state": expected_state}


def _payload(bundle: Mapping[str, Any]) -> dict[str, Any]:
    return {
        "schema": bundle.get("schema"),
        "created_at": bundle.get("created_at"),
        "experiment_spec": bundle.get("experiment_spec"),
        "execution_result": bundle.get("execution_result"),
        "provenance": bundle.get("provenance"),
    }


def create_evidence_bundle(
    experiment_spec: Mapping[str, Any],
    execution_result: Mapping[str, Any],
    *,
    provenance: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Create a content-digested evidence package; validation remains separate."""
    bundle = {
        "schema": EVIDENCE_SCHEMA,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "experiment_spec": deepcopy(dict(experiment_spec)),
        "execution_result": deepcopy(dict(execution_result)),
        "provenance": deepcopy(dict(provenance or {})),
    }
    bundle["content_digest"] = _digest(_payload(bundle))
    return bundle


def validate_evidence_bundle(bundle: Mapping[str, Any]) -> dict[str, Any]:
    """Recompute package integrity and validate all required simulation evidence."""
    errors: list[str] = []
    if not isinstance(bundle, Mapping):
        return {"valid": False, "errors": ["bundle must be an object"],
                "evidence_status": "REJECTED"}
    if bundle.get("schema") != EVIDENCE_SCHEMA:
        errors.append("unsupported evidence bundle schema")
    try:
        if bundle.get("content_digest") != _digest(_payload(bundle)):
            errors.append("bundle content digest mismatch")
    except (TypeError, ValueError):
        errors.append("bundle payload is not canonical JSON data")

    spec = bundle.get("experiment_spec")
    result = bundle.get("execution_result")
    provenance = bundle.get("provenance")
    if not isinstance(spec, Mapping):
        errors.append("experiment_spec must be an object")
    else:
        errors.extend(f"experiment spec: {item}" for item in validate_experiment_spec(spec))
    if not isinstance(result, Mapping):
        errors.append("execution_result must be an object")
        result = {}
    if not isinstance(provenance, Mapping):
        errors.append("provenance must be an object")

    if result.get("schema") != SIMULATION_SCHEMA:
        errors.append("execution result schema mismatch")
    if result.get("execution_mode") != "simulation" or result.get("synthetic") is not True:
        errors.append("only explicitly synthetic simulation results are accepted")
    if result.get("status") not in {"ELIGIBLE_FOR_HUMAN_REVIEW", "INCONCLUSIVE_OR_SUSPENDED"}:
        errors.append("execution result status is missing or unsupported")

    claim_gate = result.get("claim_gate")
    if not isinstance(claim_gate, Mapping):
        errors.append("claim_gate is required")
    elif claim_gate.get("scientific_claim_promoted") is not False:
        errors.append("scientific claim promotion is prohibited by this evidence gate")

    iterations = result.get("iterations")
    if not isinstance(iterations, list) or not iterations:
        errors.append("at least one execution iteration is required")
        iterations = []
    all_measurements: list[Mapping[str, Any]] = []
    for index, iteration in enumerate(iterations, start=1):
        if not isinstance(iteration, Mapping):
            errors.append(f"iteration {index} must be an object")
            continue
        if iteration.get("execution_mode") != "simulation" or iteration.get("synthetic") is not True:
            errors.append(f"iteration {index} is not marked as synthetic simulation")
        if iteration.get("disposition") != "COMPLETED_SIMULATION":
            errors.append(f"iteration {index} did not complete")
        if iteration.get("anomalies") != []:
            errors.append(f"iteration {index} contains anomalies")
        monitoring = iteration.get("monitoring")
        if (not isinstance(monitoring, list) or not monitoring
                or any(not isinstance(item, Mapping)
                       or item.get("status") != "SAFE_TO_CONTINUE"
                       for item in monitoring)):
            errors.append(f"iteration {index} lacks safe monitoring dispositions")
        replay = iteration.get("replay")
        replay_ok = isinstance(replay, Mapping) and replay.get("reproduced") is True
        if not replay_ok:
            errors.append(f"iteration {index} lacks successful deterministic replay")
        raw = iteration.get("result")
        if (not isinstance(raw, Mapping) or raw.get("synthetic") is not True
                or raw.get("execution_mode") != "simulation"):
            errors.append(f"iteration {index} result is not synthetic simulation")
            continue
        if replay_ok:
            try:
                raw_digest = _digest(raw)
                if (replay.get("replay_digest") != raw_digest
                        or replay.get("expected_digest") != raw_digest):
                    errors.append(f"iteration {index} replay digest does not match retained result")
            except (TypeError, ValueError):
                errors.append(f"iteration {index} replay result is not canonical JSON data")
        measurements = raw.get("measurements")
        if not isinstance(measurements, list) or not measurements:
            errors.append(f"iteration {index} has no measurements")
            continue
        for measurement in measurements:
            if not isinstance(measurement, Mapping):
                errors.append(f"iteration {index} contains malformed measurement")
                continue
            all_measurements.append(measurement)
            if measurement.get("synthetic") is not True:
                errors.append("measurement is not marked synthetic")
            if measurement.get("status") != "SYNTHETIC_SIMULATION_ONLY":
                errors.append("measurement synthetic status marker is missing")
            if not _finite_number(measurement.get("value")):
                errors.append("measurement value must be finite")
            if not isinstance(measurement.get("unit"), str) or not measurement.get("unit"):
                errors.append("measurement unit is required")
            declared_samples = spec.get("sample_ids", []) if isinstance(spec, Mapping) else []
            if (not isinstance(declared_samples, list)
                    or measurement.get("sample_id") not in declared_samples):
                errors.append("measurement sample is not declared in experiment specification")

    if not all_measurements:
        errors.append("no verifiable measurements found")
    ledger_events = result.get("ledger")
    ledger = _verify_ledger(ledger_events)
    if not ledger["valid"]:
        errors.extend(f"ledger: {item}" for item in ledger["errors"])
    if isinstance(ledger_events, list) and isinstance(spec, Mapping):
        for event in ledger_events:
            if isinstance(event, Mapping) and event.get("experiment_id") != spec.get("experiment_id"):
                errors.append("ledger event experiment_id does not match experiment specification")
                break
    declared_ledger = result.get("ledger_verification")
    if not isinstance(declared_ledger, Mapping) or declared_ledger.get("valid") is not True:
        errors.append("execution result does not declare a valid ledger")
    if result.get("status") == "ELIGIBLE_FOR_HUMAN_REVIEW":
        if ledger["state"] != "COMPLETED":
            errors.append("human-review eligibility requires COMPLETED ledger state")
        if not isinstance(claim_gate, Mapping) or claim_gate.get("status") != "ELIGIBLE_FOR_HUMAN_REVIEW":
            errors.append("claim gate status is inconsistent")
        if result.get("reproduction_passed") is not True or result.get("anomaly_free") is not True:
            errors.append("human-review eligibility requires replay and anomaly gates")
    return {
        "valid": not errors,
        "errors": errors,
        "evidence_status": "SOFTWARE_EVIDENCE_VALIDATED" if not errors else "REJECTED",
        "content_digest": bundle.get("content_digest"),
        "measurement_count": len(all_measurements),
        "ledger_state": ledger["state"],
        "limitations": [
            "Digest verification detects accidental or unsophisticated content changes only; it does not authenticate origin.",
            "Synthetic simulation outputs are not physical measurements or scientific proof.",
            "This validator is not an independent implementation or independent scientific reproduction.",
            "Human review is required; claims are never automatically promoted.",
        ],
    }


def run_adversarial_evidence_checks(bundle: Mapping[str, Any]) -> dict[str, Any]:
    """Mutate isolated copies and ensure the evidence validator rejects each attack."""
    attacks: list[tuple[str, Callable[[dict[str, Any]], None]]] = []

    def tamper_measurement(copy: dict[str, Any]) -> None:
        copy["execution_result"]["iterations"][0]["result"]["measurements"][0]["value"] += 1.0

    def claim_physical(copy: dict[str, Any]) -> None:
        copy["execution_result"]["execution_mode"] = "physical"

    def promote_claim(copy: dict[str, Any]) -> None:
        copy["execution_result"]["claim_gate"]["scientific_claim_promoted"] = True

    def remove_sample_binding(copy: dict[str, Any]) -> None:
        copy["experiment_spec"]["sample_ids"] = []

    def corrupt_ledger(copy: dict[str, Any]) -> None:
        copy["execution_result"]["ledger"][0]["reason"] = "attacker modified event"

    def erase_synthetic_marker(copy: dict[str, Any]) -> None:
        copy["execution_result"]["iterations"][0]["result"]["measurements"][0]["synthetic"] = False

    attacks.extend([
        ("measurement_tampering", tamper_measurement),
        ("physical_mode_spoofing", claim_physical),
        ("scientific_claim_promotion", promote_claim),
        ("sample_provenance_removal", remove_sample_binding),
        ("ledger_tampering", corrupt_ledger),
        ("synthetic_marker_removal", erase_synthetic_marker),
    ])
    outcomes = []
    for name, mutate in attacks:
        candidate = deepcopy(dict(bundle))
        mutate(candidate)
        verdict = validate_evidence_bundle(candidate)
        outcomes.append({
            "attack": name,
            "rejected": not verdict["valid"],
            "detected_errors": verdict["errors"],
        })
    return {
        "all_attacks_rejected": bool(outcomes) and all(item["rejected"] for item in outcomes),
        "attack_count": len(outcomes),
        "outcomes": outcomes,
        "scope": "Deterministic software mutation tests only; not a security penetration test.",
    }
