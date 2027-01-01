"""Independent reproduction receipts for TGA-Ω M2.7.

The verifier independently recomputes the plan contract and static dry-run
from their declared inputs, verifies the M2.6 authorization receipt, and
signs a result with a reviewer key distinct from the authorizer's key.
This is an evidence-reproduction record, not execution authorization or a
TECT-X acceptance decision.
"""
from __future__ import annotations

import hashlib
import heapq
import json
import re
from collections.abc import Mapping
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from imia.tga_authorization import (
    TgaAuthorizationError,
    _verify_enrolled_key,
    authorization_signing_payload,
    validate_tga_authorization_receipt,
)

VERIFICATION_SCHEMA = "imia.tga.independent-verification-receipt.v1"
DOMAIN = b"IMIA-TGA-OMEGA-INDEPENDENT-VERIFICATION-V1\\0"
_SHA256 = re.compile(r"[0-9a-f]{64}\\Z")
_PLAN_FIELDS = {
    "schema", "plan_id", "parent_gap_id", "source_state_digest",
    "target_state_digest", "source_gap_digest", "preconditions",
    "postconditions", "dependencies", "resource_budget", "risk_level",
    "execution", "authorization", "assurance", "plan_digest",
}
_DRY_FIELDS = {
    "schema", "simulation_mode", "plan_id", "plan_digest",
    "source_state_digest", "target_state_digest", "simulator_id",
    "simulator_version", "operations", "operation_order",
    "operation_graph_errors", "estimated_resources",
    "declared_resource_limits", "budget_errors", "status",
    "execution_observed", "actual_resource_usage", "prerequisite_completion",
    "evidence_authenticity", "evidence_truth", "independent_verification",
    "execution", "authorization", "gap_closure", "simulation_digest",
}
_OPERATION_FIELDS = {
    "operation_id", "dependencies", "estimated_time_seconds",
    "estimated_operation_count", "estimated_memory_mb",
}


class TgaIndependentVerificationError(ValueError):
    """Raised when independent reproduction or verifier authentication fails."""


def _canonical(value: Any) -> bytes:
    try:
        return json.dumps(
            value, sort_keys=True, separators=(",", ":"),
            ensure_ascii=False, allow_nan=False,
        ).encode("utf-8")
    except (TypeError, ValueError) as exc:
        raise TgaIndependentVerificationError(
            "verification evidence must be finite JSON-compatible data"
        ) from exc


def _utc(value: Any, field: str) -> datetime:
    if not isinstance(value, str):
        raise TgaIndependentVerificationError(
            f"{field} must be an explicit UTC ISO-8601 timestamp"
        )
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise TgaIndependentVerificationError(
            f"{field} must be an explicit UTC ISO-8601 timestamp"
        ) from exc
    if parsed.tzinfo is None or parsed.utcoffset() != timezone.utc.utcoffset(parsed):
        raise TgaIndependentVerificationError(
            f"{field} must be an explicit UTC ISO-8601 timestamp"
        )
    return parsed


def independent_verification_signing_payload(
    *, verification_id: str, plan_digest: str, dry_run_digest: str,
    authorization_receipt_digest: str, verified_by: str, issued_at: str,
) -> bytes:
    """Return domain-separated canonical bytes for an independent verifier signature."""
    payload = {
        "schema": VERIFICATION_SCHEMA,
        "verification_id": verification_id,
        "purpose": "INDEPENDENT_REPRODUCTION_OF_TGA_PLAN_AND_DRY_RUN",
        "plan_digest": plan_digest,
        "dry_run_digest": dry_run_digest,
        "authorization_receipt_digest": authorization_receipt_digest,
        "verified_by": verified_by,
        "issued_at": issued_at,
        "result": "INDEPENDENTLY_REPRODUCED",
    }
    return DOMAIN + _canonical(payload)


def _reproduce_plan(plan: Any) -> list[str]:
    if not isinstance(plan, Mapping) or set(plan) != _PLAN_FIELDS:
        return ["plan fields do not match the M2.2 contract"]
    if plan.get("schema") != "imia.tga.transformation-plan.v1":
        return ["plan schema is invalid"]
    for field in ("source_state_digest", "target_state_digest", "source_gap_digest"):
        value = plan.get(field)
        if not isinstance(value, str) or not _SHA256.fullmatch(value):
            return [f"{field} is not a lowercase SHA-256 digest"]
    if plan.get("execution") != "NOT_AUTHORIZED":
        return ["plan execution boundary is not fail-closed"]
    if plan.get("authorization") != {
        "status": "NOT_REQUESTED",
        "authorized_plan_digest": None,
        "authorized_by": None,
    }:
        return ["plan authorization boundary is invalid"]
    if plan.get("assurance") != {
        "preconditions_verified": "NOT_ASSESSED",
        "postconditions_verified": "NOT_PERFORMED",
        "independent_review": "NOT_PERFORMED",
    }:
        return ["plan assurance boundary is invalid"]
    for field in ("plan_id", "parent_gap_id"):
        value = plan.get(field)
        if not isinstance(value, str) or not value or value.strip() != value:
            return [f"{field} is invalid"]
    for field in ("preconditions", "postconditions", "dependencies"):
        value = plan.get(field)
        if not isinstance(value, list):
            return [f"{field} must be a list"]
        if any(not isinstance(item, str) or not item.strip() for item in value):
            return [f"{field} contains an invalid string"]
        if len(value) != len(set(value)):
            return [f"{field} contains duplicates"]
    budget = plan.get("resource_budget")
    if not isinstance(budget, Mapping) or set(budget) != {
        "time_seconds", "max_operations", "max_memory_mb"
    }:
        return ["plan resource budget is invalid"]
    if any(
        isinstance(value, bool) or not isinstance(value, int) or value <= 0
        for value in budget.values()
    ):
        return ["plan resource budget values must be positive integers"]
    if not isinstance(plan.get("risk_level"), str) or plan.get("risk_level") not in {"LOW", "MODERATE", "HIGH", "CRITICAL"}:
        return ["plan risk level is invalid"]
    payload = {key: value for key, value in plan.items() if key != "plan_digest"}
    expected = hashlib.sha256(_canonical(payload)).hexdigest()
    if plan.get("plan_digest") != expected:
        return ["plan digest does not match independently recomputed payload"]
    return []


def _reproduce_dry_run(evidence: Any, plan: Mapping[str, Any]) -> list[str]:
    if not isinstance(evidence, Mapping) or set(evidence) != _DRY_FIELDS:
        return ["dry-run fields do not match the M2.5 contract"]
    if evidence.get("schema") != "imia.tga.dry-run-evidence.v1":
        return ["dry-run schema is invalid"]
    for field in ("plan_id", "plan_digest", "source_state_digest", "target_state_digest"):
        if evidence.get(field) != plan.get(field):
            return [f"dry-run {field} is not bound to the supplied plan"]
    if evidence.get("simulation_mode") != "STATIC_NON_EXECUTING":
        return ["dry-run mode is not static and non-executing"]
    for field in ("simulator_id", "simulator_version"):
        value = evidence.get(field)
        if not isinstance(value, str) or not value or value.strip() != value:
            return [f"{field} is invalid"]
    operations = evidence.get("operations")
    if not isinstance(operations, list) or not operations:
        return ["dry-run operations must be a non-empty list"]
    by_id: dict[str, dict[str, Any]] = {}
    for index, operation in enumerate(operations):
        if not isinstance(operation, Mapping) or set(operation) != _OPERATION_FIELDS:
            return [f"operation {index} does not match the M2.5 schema"]
        operation_id = operation.get("operation_id")
        deps = operation.get("dependencies")
        if not isinstance(operation_id, str) or not operation_id or operation_id.strip() != operation_id:
            return [f"operation {index} has an invalid ID"]
        if operation_id in by_id:
            return ["operation IDs are not unique"]
        if not isinstance(deps, list) or any(
            not isinstance(dep, str) or not dep or dep.strip() != dep for dep in deps
        ):
            return [f"operation {operation_id} has invalid dependencies"]
        if len(deps) != len(set(deps)) or operation_id in deps:
            return [f"operation {operation_id} has duplicate or self dependencies"]
        for field in ("estimated_time_seconds", "estimated_operation_count", "estimated_memory_mb"):
            value = operation.get(field)
            if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
                return [f"operation {operation_id} has invalid {field}"]
        by_id[operation_id] = dict(operation)
    missing = sorted({
        dep for operation in by_id.values() for dep in operation["dependencies"]
        if dep not in by_id
    })
    if missing:
        return ["dry-run has missing operation dependencies"]
    indegree = {key: 0 for key in by_id}
    outgoing = {key: [] for key in by_id}
    for key, operation in by_id.items():
        for dep in operation["dependencies"]:
            indegree[key] += 1
            outgoing[dep].append(key)
    ready = [key for key, degree in indegree.items() if degree == 0]
    heapq.heapify(ready)
    order = []
    while ready:
        key = heapq.heappop(ready)
        order.append(key)
        for child in sorted(outgoing[key]):
            indegree[child] -= 1
            if indegree[child] == 0:
                heapq.heappush(ready, child)
    if len(order) != len(by_id):
        return ["dry-run operation graph contains a cycle"]
    normalized = sorted(
        (
            {
                "operation_id": op["operation_id"],
                "dependencies": sorted(op["dependencies"]),
                "estimated_time_seconds": op["estimated_time_seconds"],
                "estimated_operation_count": op["estimated_operation_count"],
                "estimated_memory_mb": op["estimated_memory_mb"],
            }
            for op in by_id.values()
        ),
        key=lambda item: item["operation_id"],
    )
    if operations != normalized:
        return ["dry-run operations are not in canonical normalized form"]
    estimated = {
        "time_seconds": sum(op["estimated_time_seconds"] for op in normalized),
        "operation_count": sum(op["estimated_operation_count"] for op in normalized),
        "memory_mb_aggregate": sum(op["estimated_memory_mb"] for op in normalized),
    }
    budget = plan["resource_budget"]
    limits = {
        "time_seconds": budget["time_seconds"],
        "operation_count": budget["max_operations"],
        "memory_mb": budget["max_memory_mb"],
    }
    over = []
    if estimated["time_seconds"] > limits["time_seconds"]:
        over.append("TIME_BUDGET_EXCEEDED")
    if estimated["operation_count"] > limits["operation_count"]:
        over.append("OPERATION_BUDGET_EXCEEDED")
    if estimated["memory_mb_aggregate"] > limits["memory_mb"]:
        over.append("MEMORY_BUDGET_EXCEEDED")
    status = "BUDGET_EXCEEDED" if over else "STATIC_ESTIMATE_WITHIN_DECLARED_BUDGET"
    if (
        evidence.get("operation_order") != order
        or evidence.get("operation_graph_errors") != []
        or evidence.get("estimated_resources") != estimated
        or evidence.get("declared_resource_limits") != limits
        or evidence.get("budget_errors") != over
        or evidence.get("status") != status
    ):
        return ["dry-run does not match independently recomputed graph or resource analysis"]
    boundaries = {
        "execution_observed": False,
        "actual_resource_usage": "NOT_MEASURED",
        "prerequisite_completion": "NOT_ASSESSED",
        "evidence_authenticity": "UNVERIFIED",
        "evidence_truth": "UNVERIFIED",
        "independent_verification": "NOT_PERFORMED",
        "execution": "NOT_AUTHORIZED",
        "authorization": "NOT_REQUESTED",
        "gap_closure": "NOT_AUTHORIZED",
    }
    if any(evidence.get(key) != value for key, value in boundaries.items()):
        return ["dry-run authority or observation boundary is invalid"]
    payload = {key: value for key, value in evidence.items() if key != "simulation_digest"}
    expected = hashlib.sha256(_canonical(payload)).hexdigest()
    if evidence.get("simulation_digest") != expected:
        return ["dry-run digest does not match independently recomputed payload"]
    return []


def create_independent_verification_receipt(
    plan: Mapping[str, Any],
    dry_run_evidence: Mapping[str, Any],
    authorization_receipt: Mapping[str, Any],
    *,
    verification_id: str,
    verified_by: str,
    verifier_key_id: str,
    verifier_signature_hex: str,
    issued_at: str,
    verification_time: str,
    registry_path: str | Path,
) -> dict[str, Any]:
    """Independently reproduce M2.2/M2.5 evidence and authenticate a distinct verifier."""
    for field, value in (("verification_id", verification_id), ("verified_by", verified_by)):
        if not isinstance(value, str) or not value or value.strip() != value:
            raise TgaIndependentVerificationError(f"{field} must be a non-empty trimmed string")
    issued = _utc(issued_at, "issued_at")
    verified = _utc(verification_time, "verification_time")
    if verified < issued:
        raise TgaIndependentVerificationError("verification_time precedes verifier receipt issuance")
    plan_errors = _reproduce_plan(plan)
    if plan_errors:
        raise TgaIndependentVerificationError("independent plan reproduction failed: " + "; ".join(plan_errors))
    dry_errors = _reproduce_dry_run(dry_run_evidence, plan)
    if dry_errors:
        raise TgaIndependentVerificationError("independent dry-run reproduction failed: " + "; ".join(dry_errors))
    # First reproduce the original M2.6 receipt at its recorded verification
    # instant, then independently recheck its signature and key policy now.
    recorded_auth_time = authorization_receipt.get("verification_time")
    auth_errors = validate_tga_authorization_receipt(
        authorization_receipt, plan, dry_run_evidence,
        registry_path=registry_path, verification_time=recorded_auth_time,
    )
    if auth_errors:
        raise TgaIndependentVerificationError(
            "M2.6 authorization receipt is invalid: " + "; ".join(auth_errors)
        )
    try:
        auth_issued = _utc(authorization_receipt.get("issued_at"), "authorization.issued_at")
        auth_expires = _utc(authorization_receipt.get("expires_at"), "authorization.expires_at")
        auth_now = _utc(verification_time, "verification_time")
        if not auth_issued <= auth_now < auth_expires:
            raise TgaIndependentVerificationError(
                "M2.6 authorization is not currently within its validity interval"
            )
        auth_message = authorization_signing_payload(
            authorization_id=authorization_receipt["authorization_id"],
            plan_digest=plan["plan_digest"],
            dry_run_digest=dry_run_evidence["simulation_digest"],
            decision=authorization_receipt["decision"],
            authorized_by=authorization_receipt["authorized_by"],
            issued_at=authorization_receipt["issued_at"],
            expires_at=authorization_receipt["expires_at"],
        )
        _verify_enrolled_key(
            key_id=authorization_receipt["key_id"],
            signature_hex=authorization_receipt["signature_hex"],
            message=auth_message,
            authorized_by=authorization_receipt["authorized_by"],
            registry_path=registry_path,
            verification_time=verification_time,
            issued_at=authorization_receipt["issued_at"],
        )
    except (KeyError, TgaAuthorizationError) as exc:
        raise TgaIndependentVerificationError(
            "M2.6 authorization is not currently valid: " + str(exc)
        ) from exc
    if authorization_receipt.get("decision") != "APPROVE_PLAN":
        raise TgaIndependentVerificationError("independent reproduction requires an approved plan receipt")
    if (
        verifier_key_id == authorization_receipt.get("key_id")
        or verified_by == authorization_receipt.get("authorized_by")
    ):
        raise TgaIndependentVerificationError(
            "independent verifier must be distinct from the authorizing reviewer and key"
        )
    message = independent_verification_signing_payload(
        verification_id=verification_id,
        plan_digest=plan["plan_digest"],
        dry_run_digest=dry_run_evidence["simulation_digest"],
        authorization_receipt_digest=authorization_receipt["receipt_digest"],
        verified_by=verified_by,
        issued_at=issued_at,
    )
    try:
        _verify_enrolled_key(
            key_id=verifier_key_id, signature_hex=verifier_signature_hex,
            message=message, authorized_by=verified_by, registry_path=registry_path,
            verification_time=verification_time, issued_at=issued_at,
        )
    except TgaAuthorizationError as exc:
        raise TgaIndependentVerificationError(
            "independent verifier authentication failed: " + str(exc)
        ) from exc
    payload = {
        "schema": VERIFICATION_SCHEMA,
        "verification_id": verification_id,
        "purpose": "INDEPENDENT_REPRODUCTION_OF_TGA_PLAN_AND_DRY_RUN",
        "plan_id": plan["plan_id"],
        "plan_digest": plan["plan_digest"],
        "dry_run_digest": dry_run_evidence["simulation_digest"],
        "authorization_receipt_digest": authorization_receipt["receipt_digest"],
        "verified_by": verified_by,
        "verifier_key_id": verifier_key_id,
        "verifier_signature_hex": verifier_signature_hex,
        "issued_at": issued_at,
        "verification_time": verification_time,
        "checks": {
            "plan_integrity": "PASS",
            "dry_run_reproduction": "PASS",
            "authorization_signature": "PASS",
            "reviewer_separation": "PASS",
        },
        "result": "INDEPENDENTLY_REPRODUCED",
        "execution": "NOT_AUTHORIZED",
        "tect_x_decision": "NOT_ISSUED",
        "gap_closure": "NOT_AUTHORIZED",
    }
    payload["verification_receipt_digest"] = hashlib.sha256(_canonical(payload)).hexdigest()
    return payload


def validate_independent_verification_receipt(
    receipt: Any,
    plan: Mapping[str, Any],
    dry_run_evidence: Mapping[str, Any],
    authorization_receipt: Mapping[str, Any],
    *,
    registry_path: str | Path,
    verification_time: str,
) -> list[str]:
    """Recompute every independent check and authenticate the verifier signature."""
    if not isinstance(receipt, Mapping):
        return ["independent verification receipt must be an object"]
    fields = {
        "schema", "verification_id", "purpose", "plan_id", "plan_digest",
        "dry_run_digest", "authorization_receipt_digest", "verified_by",
        "verifier_key_id", "verifier_signature_hex", "issued_at",
        "verification_time", "checks", "result", "execution",
        "tect_x_decision", "gap_closure", "verification_receipt_digest",
    }
    if set(receipt) != fields:
        return ["independent verification receipt fields do not match the contract"]
    try:
        issued = _utc(receipt["issued_at"], "issued_at")
        recorded = _utc(receipt["verification_time"], "receipt.verification_time")
        current = _utc(verification_time, "verification_time")
        if not issued <= recorded <= current:
            return ["receipt verification time is inconsistent with the requested current time"]
        rebuilt = create_independent_verification_receipt(
            plan, dry_run_evidence, authorization_receipt,
            verification_id=receipt["verification_id"],
            verified_by=receipt["verified_by"],
            verifier_key_id=receipt["verifier_key_id"],
            verifier_signature_hex=receipt["verifier_signature_hex"],
            issued_at=receipt["issued_at"],
            verification_time=verification_time,
            registry_path=registry_path,
        )
    except (KeyError, TgaIndependentVerificationError) as exc:
        return [str(exc)]
    stable_fields = set(rebuilt) - {"verification_time", "verification_receipt_digest"}
    if any(receipt.get(key) != rebuilt.get(key) for key in stable_fields):
        return ["independent verification receipt differs from recomputed evidence or policy"]
    original_payload = {
        key: value for key, value in receipt.items()
        if key != "verification_receipt_digest"
    }
    expected_digest = hashlib.sha256(_canonical(original_payload)).hexdigest()
    if receipt.get("verification_receipt_digest") != expected_digest:
        return ["independent verification receipt digest is invalid"]
    return []
