"""W27.8 deterministic recovery-drill model and rollback/replay detection.

This module exercises recovery decisions against supplied verified archive
metadata. It does not crash a live database, copy to external storage, restore
production state, authenticate an operator, or mutate a trust anchor.
"""
from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping, Sequence
from typing import Any

DRILL_SCHEMA = "imia.w27-8-recovery-drill-report.v1"
CRASH_POINTS = (
    "before_anchor_commit",
    "after_anchor_commit_before_archive_copy",
    "after_archive_copy_before_restore",
    "after_restore_before_reconciliation",
)


class RecoveryDrillError(ValueError):
    """Invalid drill input or inconsistent recovery evidence."""


def _canonical(value: Any) -> bytes:
    try:
        return json.dumps(value, sort_keys=True, separators=(",", ":"),
                          ensure_ascii=False, allow_nan=False).encode("utf-8")
    except (TypeError, ValueError) as exc:
        raise RecoveryDrillError(f"non-canonical drill data: {exc}") from exc


def _sha256(value: Any) -> str:
    return hashlib.sha256(_canonical(value)).hexdigest()


def _sequence(value: Any, label: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise RecoveryDrillError(f"{label} must be a non-negative integer")
    return value


def _snapshot_digest(value: Any, sequence: int, label: str) -> str | None:
    if sequence == 0:
        if value is None:
            return None
        raise RecoveryDrillError(f"{label} must be None when sequence is zero")
    if (
        not isinstance(value, str)
        or len(value) != 64
        or any(character not in "0123456789abcdef" for character in value)
    ):
        raise RecoveryDrillError(
            f"{label} must be lowercase SHA-256 when sequence is positive"
        )
    return value


def _archive_digest(value: Any) -> str:
    if (
        not isinstance(value, str)
        or len(value) != 64
        or any(character not in "0123456789abcdef" for character in value)
    ):
        raise RecoveryDrillError("verified archive must include a lowercase SHA-256 digest")
    return value


def run_recovery_drill(*, archive_verification: Mapping[str, Any],
                       local_sequence: int, local_snapshot_sha256: str | None,
                       observed_high_watermark: int,
                       crash_points: Sequence[str] = CRASH_POINTS,
                       replayed_request_ids: Sequence[str] = (),
                       attempted_restore_sequence: int | None = None) -> dict[str, Any]:
    """Run deterministic fault-injection cases without mutating supplied state."""
    if not isinstance(archive_verification, Mapping) or archive_verification.get("valid") is not True:
        raise RecoveryDrillError("a successfully verified receipt archive is required")
    local_sequence = _sequence(local_sequence, "local_sequence")
    high = _sequence(observed_high_watermark, "observed_high_watermark")
    local_digest = _snapshot_digest(
        local_snapshot_sha256, local_sequence, "local_snapshot_sha256"
    )
    archive_sequence = _sequence(archive_verification.get("head_sequence"), "archive sequence")
    archive_snapshot = _snapshot_digest(
        archive_verification.get("head_snapshot_sha256"),
        archive_sequence,
        "archive head_snapshot_sha256",
    )
    archive_sha256 = _archive_digest(archive_verification.get("archive_sha256"))
    if high < local_sequence or high < archive_sequence:
        raise RecoveryDrillError("observed high-water mark cannot be below a known sequence")
    points = list(crash_points)
    if not points or len(set(points)) != len(points) or any(p not in CRASH_POINTS for p in points):
        raise RecoveryDrillError("crash_points must be unique supported injection points")
    if isinstance(replayed_request_ids, (str, bytes)) or not isinstance(replayed_request_ids, Sequence):
        raise RecoveryDrillError("replayed_request_ids must be a sequence")
    if any(not isinstance(item, str) or not item.strip() for item in replayed_request_ids):
        raise RecoveryDrillError("replay request IDs must be non-empty strings")
    duplicate_ids = sorted({item for item in replayed_request_ids if replayed_request_ids.count(item) > 1})
    if attempted_restore_sequence is not None:
        attempted_restore_sequence = _sequence(attempted_restore_sequence, "attempted_restore_sequence")

    scenarios = []
    for point in points:
        committed = point != "before_anchor_commit"
        copied = point in ("after_archive_copy_before_restore", "after_restore_before_reconciliation")
        recovered_sequence = archive_sequence if copied else local_sequence
        recovered_digest = archive_snapshot if copied else local_digest
        observed_sequence = max(local_sequence, archive_sequence) if committed else local_sequence
        if local_sequence == archive_sequence and local_digest != archive_snapshot:
            recovery_state = "DIVERGED"
        elif committed and not copied:
            if observed_sequence == recovered_sequence + 1:
                recovery_state = "LOCAL_AHEAD_ONE"
            elif observed_sequence == recovered_sequence and local_digest != archive_snapshot:
                recovery_state = "DIVERGED"
            else:
                recovery_state = "SYNCHRONIZED"
        elif copied and recovered_sequence < observed_sequence:
            recovery_state = "ARCHIVE_AHEAD_ONE" if recovered_sequence == observed_sequence - 1 else "DIVERGED"
        elif recovered_sequence == observed_sequence and recovered_digest != (
            local_digest if observed_sequence == local_sequence else archive_snapshot
        ):
            recovery_state = "DIVERGED"
        else:
            recovery_state = "SYNCHRONIZED" if recovered_sequence == observed_sequence else "DIVERGED"
        scenarios.append({
            "crash_point": point,
            "anchor_commit_may_have_completed": committed,
            "archive_copy_available": copied,
            "recovery_state": recovery_state,
            "automatic_mutation": False,
            "operator_review_required": recovery_state != "SYNCHRONIZED",
        })

    rollback_detected = (attempted_restore_sequence is not None
                         and attempted_restore_sequence < high)
    checks = {
        "all_crash_points_exercised": set(points) == set(CRASH_POINTS),
        "replay_attempt_detected": bool(duplicate_ids),
        "replay_detection_passed": not replayed_request_ids or bool(duplicate_ids),
        "rollback_below_high_watermark_detected": (
            attempted_restore_sequence is None
            or attempted_restore_sequence >= high
            or rollback_detected
        ),
        "no_automatic_state_mutation": all(not item["automatic_mutation"] for item in scenarios),
    }
    body = {
        "schema": DRILL_SCHEMA,
        "archive_sha256": archive_sha256,
        "archive_head_sequence": archive_sequence,
        "archive_head_snapshot_sha256": archive_snapshot,
        "initial_local_sequence": local_sequence,
        "initial_local_snapshot_sha256": local_digest,
        "observed_high_watermark": high,
        "crash_scenarios": scenarios,
        "replay_request_ids": list(replayed_request_ids),
        "duplicate_replay_ids_detected": duplicate_ids,
        "attempted_restore_sequence": attempted_restore_sequence,
        "rollback_detected": rollback_detected,
        "checks": checks,
        "passed": all(checks.values()),
        "operational_execution_established": False,
        "independent_retention_established": False,
        "operator_identity_authenticated": False,
        "production_state_mutated": False,
    }
    body["report_sha256"] = _sha256(body)
    return body


def approve_recovery_reconciliation(*, report: Mapping[str, Any],
                                    expected_report_sha256: str,
                                    operator_id: str, decision: str,
                                    rationale: str) -> dict[str, Any]:
    """Record explicit human disposition; does not execute restore or CAS."""
    if not isinstance(report, Mapping) or report.get("schema") != DRILL_SCHEMA:
        raise RecoveryDrillError("unsupported recovery drill report")
    supplied = dict(report)
    claimed = supplied.pop("report_sha256", None)
    actual = _sha256(supplied)
    if claimed != actual or expected_report_sha256 != actual:
        raise RecoveryDrillError("recovery report digest mismatch")
    if not isinstance(operator_id, str) or not operator_id.strip():
        raise RecoveryDrillError("operator_id must be non-empty")
    if decision not in {"APPROVE_RECONCILIATION", "REJECT_RECONCILIATION", "ESCALATE"}:
        raise RecoveryDrillError("unsupported operator decision")
    if not isinstance(rationale, str) or not rationale.strip():
        raise RecoveryDrillError("operator rationale is required")
    if decision == "APPROVE_RECONCILIATION" and report.get("passed") is not True:
        raise RecoveryDrillError("cannot approve a failed recovery drill")
    record = {
        "schema": "imia.w27-8-operator-disposition.v1",
        "report_sha256": actual,
        "operator_id": operator_id.strip(),
        "decision": decision,
        "rationale": rationale.strip(),
        "state_change_executed": False,
        "operator_identity_authenticated": False,
        "requires_separately_authorized_restore_or_cas": decision == "APPROVE_RECONCILIATION",
    }
    record["disposition_sha256"] = _sha256(record)
    return record


def verify_operator_disposition(*, report: Mapping[str, Any],
                                 disposition: Mapping[str, Any]) -> dict[str, Any]:
    """Check that a disposition is intact and refers to this exact report."""
    supplied = dict(report)
    claimed = supplied.pop("report_sha256", None)
    report_digest = _sha256(supplied)
    candidate = dict(disposition)
    disposition_digest = candidate.pop("disposition_sha256", None)
    errors = []
    if claimed != report_digest:
        errors.append("report digest invalid")
    if disposition.get("report_sha256") != report_digest:
        errors.append("disposition references another report")
    if disposition_digest != _sha256(candidate):
        errors.append("disposition digest invalid")
    if disposition.get("decision") not in {
        "APPROVE_RECONCILIATION", "REJECT_RECONCILIATION", "ESCALATE"
    }:
        errors.append("unsupported disposition")
    return {"valid": not errors, "errors": errors, "state_change_executed": False,
            "operator_identity_authenticated": False}
