"""Digest-bound, non-executing transformation-plan contracts for TGA-Ω M2.

A valid plan is a reviewable proposal bound to exact source/target state and
source-gap digests. Validation never authorizes or executes the plan.
"""
from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Mapping, Sequence
from typing import Any

PLAN_SCHEMA = "imia.tga.transformation-plan.v1"
_SHA256 = re.compile(r"^[0-9a-f]{64}$")
_RISK_LEVELS = {"LOW", "MODERATE", "HIGH", "CRITICAL"}
_BUDGET_KEYS = {"time_seconds", "max_operations", "max_memory_mb"}


def _canonical_json(value: Any) -> bytes:
    try:
        return json.dumps(
            value, sort_keys=True, separators=(",", ":"),
            ensure_ascii=False, allow_nan=False,
        ).encode("utf-8")
    except (TypeError, ValueError) as exc:
        raise ValueError("plan fields must be finite JSON-compatible values") from exc


def _digest(value: Any, name: str) -> str:
    if not isinstance(value, str) or not _SHA256.fullmatch(value):
        raise ValueError(f"{name} must be a lowercase SHA-256 digest")
    return value


def _string_list(value: Any, name: str, *, allow_empty: bool = False) -> list[str]:
    if isinstance(value, (str, bytes)) or not isinstance(value, Sequence):
        raise ValueError(f"{name} must be a sequence of non-empty strings")
    result = list(value)
    if not allow_empty and not result:
        raise ValueError(f"{name} must not be empty")
    if any(not isinstance(item, str) or not item.strip() for item in result):
        raise ValueError(f"{name} entries must be non-empty strings")
    if len(set(result)) != len(result):
        raise ValueError(f"{name} entries must be unique")
    return result


def _validate_budget(budget: Any) -> dict[str, int]:
    if not isinstance(budget, Mapping) or set(budget) != _BUDGET_KEYS:
        raise ValueError(
            "resource_budget must contain time_seconds, max_operations, max_memory_mb"
        )
    normalized = {}
    for key in sorted(_BUDGET_KEYS):
        value = budget[key]
        if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
            raise ValueError(f"resource_budget.{key} must be a positive integer")
        normalized[key] = value
    return normalized


def _plan_payload(plan: Mapping[str, Any]) -> dict[str, Any]:
    return {key: value for key, value in plan.items() if key != "plan_digest"}


def create_transformation_plan(
    *,
    plan_id: str,
    parent_gap_id: str,
    source_state_digest: str,
    target_state_digest: str,
    source_gap_digest: str,
    preconditions: Sequence[str],
    postconditions: Sequence[str],
    dependencies: Sequence[str],
    resource_budget: Mapping[str, int],
    risk_level: str,
) -> dict[str, Any]:
    """Create a deterministic proposal; it cannot authorize or execute work."""
    for name, value in (("plan_id", plan_id), ("parent_gap_id", parent_gap_id)):
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{name} must be a non-empty string")
    if plan_id.strip() != plan_id or parent_gap_id.strip() != parent_gap_id:
        raise ValueError("plan_id and parent_gap_id must not have surrounding whitespace")

    pre = _string_list(preconditions, "preconditions")
    post = _string_list(postconditions, "postconditions")
    deps = _string_list(dependencies, "dependencies", allow_empty=True)
    if plan_id in deps:
        raise ValueError("a plan cannot depend on itself")
    if not isinstance(risk_level, str) or risk_level not in _RISK_LEVELS:
        raise ValueError(f"risk_level must be one of {sorted(_RISK_LEVELS)}")

    plan = {
        "schema": PLAN_SCHEMA,
        "plan_id": plan_id,
        "parent_gap_id": parent_gap_id,
        "source_state_digest": _digest(source_state_digest, "source_state_digest"),
        "target_state_digest": _digest(target_state_digest, "target_state_digest"),
        "source_gap_digest": _digest(source_gap_digest, "source_gap_digest"),
        "preconditions": pre,
        "postconditions": post,
        "dependencies": deps,
        "resource_budget": _validate_budget(resource_budget),
        "risk_level": risk_level,
        "execution": "NOT_AUTHORIZED",
        "authorization": {
            "status": "NOT_REQUESTED",
            "authorized_plan_digest": None,
            "authorized_by": None,
        },
        "assurance": {
            "preconditions_verified": "NOT_ASSESSED",
            "postconditions_verified": "NOT_PERFORMED",
            "independent_review": "NOT_PERFORMED",
        },
    }
    plan["plan_digest"] = hashlib.sha256(_canonical_json(plan)).hexdigest()
    return plan


def validate_transformation_plan(plan: Any) -> list[str]:
    """Return structural/integrity errors; never interpret validity as approval."""
    if not isinstance(plan, Mapping):
        return ["plan must be an object"]
    errors: list[str] = []
    required = {
        "schema", "plan_id", "parent_gap_id", "source_state_digest",
        "target_state_digest", "source_gap_digest", "preconditions",
        "postconditions", "dependencies", "resource_budget", "risk_level",
        "execution", "authorization", "assurance", "plan_digest",
    }
    if set(plan) != required:
        errors.append("plan fields do not match the versioned contract")
        return errors
    if plan.get("schema") != PLAN_SCHEMA:
        errors.append(f"schema must equal {PLAN_SCHEMA}")
    for key in ("plan_id", "parent_gap_id"):
        if not isinstance(plan.get(key), str) or not plan[key].strip():
            errors.append(f"{key} must be a non-empty string")
    for key in ("source_state_digest", "target_state_digest", "source_gap_digest"):
        try:
            _digest(plan.get(key), key)
        except ValueError as exc:
            errors.append(str(exc))
    for key in ("preconditions", "postconditions"):
        try:
            _string_list(plan.get(key), key)
        except ValueError as exc:
            errors.append(str(exc))
    try:
        dependencies = _string_list(plan.get("dependencies"), "dependencies", allow_empty=True)
        if plan.get("plan_id") in dependencies:
            errors.append("a plan cannot depend on itself")
    except ValueError as exc:
        errors.append(str(exc))
    try:
        _validate_budget(plan.get("resource_budget"))
    except ValueError as exc:
        errors.append(str(exc))
    if not isinstance(plan.get("risk_level"), str) or plan.get("risk_level") not in _RISK_LEVELS:
        errors.append("risk_level is invalid")
    if plan.get("execution") != "NOT_AUTHORIZED":
        errors.append("execution must remain NOT_AUTHORIZED")
    authorization = plan.get("authorization")
    if authorization != {
        "status": "NOT_REQUESTED",
        "authorized_plan_digest": None,
        "authorized_by": None,
    }:
        errors.append("authorization must remain unrequested and unbound")
    assurance = plan.get("assurance")
    if assurance != {
        "preconditions_verified": "NOT_ASSESSED",
        "postconditions_verified": "NOT_PERFORMED",
        "independent_review": "NOT_PERFORMED",
    }:
        errors.append("assurance fields must retain their unassessed states")
    try:
        _canonical_json(dict(plan))
        expected = hashlib.sha256(_canonical_json(_plan_payload(plan))).hexdigest()
        if plan.get("plan_digest") != expected:
            errors.append("plan_digest does not match canonical plan payload")
    except ValueError as exc:
        errors.append(str(exc))
    return errors


def verify_plan_integrity(plan: Any) -> bool:
    """Return true only for a structurally valid, digest-consistent proposal."""
    return not validate_transformation_plan(plan)
