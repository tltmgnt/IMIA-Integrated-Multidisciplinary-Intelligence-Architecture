"""Read-only, multi-layer research assurance dashboard data model and CLI."""

from __future__ import annotations  # noqa: I001

import argparse
import hashlib
import json
import math
import time
from collections import Counter
from pathlib import Path
from typing import Any


SCHEMA = "imia.research-assurance-dashboard.v1"


def _canonical(value: Any) -> bytes:
    return json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
        allow_nan=False,
    ).encode("utf-8")


def _digest(value: Any) -> str:
    return hashlib.sha256(_canonical(value)).hexdigest()


def _snapshot(value: Any, name: str) -> dict[str, Any] | None:
    if value is None:
        return None
    if not isinstance(value, dict):
        raise TypeError(f"{name} must be a JSON object or None")
    try:
        return json.loads(_canonical(value))
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{name} must contain finite canonical JSON data") from exc


def _status_counts(records: list[dict[str, Any]], key: str) -> dict[str, int]:
    return dict(sorted(Counter(
        str(record.get(key, "UNKNOWN")) for record in records
    ).items()))


def build_research_assurance_dashboard(
    *,
    orchestrator_snapshot: dict[str, Any] | None = None,
    cycle_assurance: dict[str, Any] | None = None,
    approval_registry_snapshot: dict[str, Any] | None = None,
    independent_review_snapshot: dict[str, Any] | None = None,
    generated_at: float | None = None,
) -> dict[str, Any]:
    """Build an auditable read-only view without deriving a global readiness score."""
    sources = {
        "orchestrator": _snapshot(orchestrator_snapshot, "orchestrator_snapshot"),
        "cycle_assurance": _snapshot(cycle_assurance, "cycle_assurance"),
        "approvals": _snapshot(approval_registry_snapshot, "approval_registry_snapshot"),
        "independent_reviews": _snapshot(
            independent_review_snapshot, "independent_review_snapshot",
        ),
    }
    timestamp = time.time() if generated_at is None else generated_at
    if (isinstance(timestamp, bool) or not isinstance(timestamp, (int, float))
            or not math.isfinite(timestamp) or timestamp < 0):
        raise ValueError("generated_at must be a non-negative timestamp")

    orchestrator = sources["orchestrator"] or {}
    cycle = sources["cycle_assurance"] or {}
    approvals = sources["approvals"] or {}
    reviews = sources["independent_reviews"] or {}

    durable_state = orchestrator.get("durable_state")
    if durable_state is not None and not isinstance(durable_state, dict):
        raise ValueError("orchestrator durable_state must be an object or None")
    durable_state = durable_state or {}

    scheduler = orchestrator.get("scheduler") or {}
    tasks = scheduler.get("tasks", []) if isinstance(scheduler, dict) else []
    if not isinstance(tasks, list) or any(not isinstance(task, dict) for task in tasks):
        raise ValueError("orchestrator scheduler.tasks must be a list of task objects")
    task_counts = _status_counts(tasks, "status")
    pending_cancellations = task_counts.get("CANCELLATION_REQUESTED", 0)
    active_tasks = sum(task_counts.get(state, 0) for state in ("SCHEDULED", "RUNNING"))

    remaining = orchestrator.get("remaining")
    spent = orchestrator.get("spent")
    if remaining is not None and (
        isinstance(remaining, bool) or not isinstance(remaining, (int, float))
        or not math.isfinite(remaining)
    ):
        raise ValueError("orchestrator remaining budget must be numeric")
    if spent is not None and (
        isinstance(spent, bool) or not isinstance(spent, (int, float))
        or not math.isfinite(spent)
    ):
        raise ValueError("orchestrator spent budget must be numeric")

    approval_records = approvals.get("records", [])
    if not isinstance(approval_records, list) or any(
        not isinstance(item, dict) for item in approval_records
    ):
        raise ValueError("approval registry records must be a list of objects")
    approval_counts = _status_counts(approval_records, "status")

    review_records = reviews.get("records", [])
    if not isinstance(review_records, list) or any(
        not isinstance(item, dict) for item in review_records
    ):
        raise ValueError("independent review records must be a list of objects")

    dossiers = cycle.get("dossiers", [])
    if not isinstance(dossiers, list) or any(not isinstance(item, dict) for item in dossiers):
        raise ValueError("cycle assurance dossiers must be a list of objects")
    blocked_dossiers = [
        {"problem_id": item.get("problem_id"), "run_id": item.get("run_id"),
         "errors": list(item.get("errors", []))}
        for item in dossiers if item.get("complete") is not True
    ]
    authenticated_reviews = sum(
        item.get("independent_review_authenticated") is True for item in dossiers
    )

    event_summary = orchestrator.get("event_summary", {})
    if not isinstance(event_summary, dict):
        raise ValueError("orchestrator event_summary must be an object")  # noqa: TRY004
    result_record_counts = orchestrator.get("result_record_counts", {})
    if not isinstance(result_record_counts, dict) or any(
        isinstance(value, bool) or not isinstance(value, int) or value < 0
        for value in result_record_counts.values()
    ):
        raise ValueError("orchestrator result_record_counts must map names to non-negative counts")

    learning = orchestrator.get("research_learning")
    if learning is not None and not isinstance(learning, dict):
        raise ValueError("research_learning must be an object")
    learning = learning or {}
    learning_metrics = learning.get("metrics", {})
    if not isinstance(learning_metrics, dict):
        raise TypeError("research_learning.metrics must be an object")

    stop_signals = []
    if orchestrator.get("state") == "LIMIT_REACHED":
        stop_signals.append("SESSION_LIMIT_REACHED")
    if remaining is not None and remaining <= 0:
        stop_signals.append("SESSION_BUDGET_EXHAUSTED")
    if orchestrator.get("audit_valid") is False:
        stop_signals.append("SESSION_AUDIT_INVALID")
    if durable_state.get("audit_valid") is False:
        stop_signals.append("DURABLE_STATE_AUDIT_INVALID")
    if isinstance(scheduler, dict) and scheduler.get("audit_valid") is False:
        stop_signals.append("SCHEDULER_AUDIT_INVALID")
    if approvals.get("audit_valid") is False:
        stop_signals.append("APPROVAL_AUDIT_INVALID")
    if reviews.get("audit_valid") is False:
        stop_signals.append("INDEPENDENT_REVIEW_AUDIT_INVALID")
    if pending_cancellations:
        stop_signals.append("PENDING_TASK_CANCELLATION")

    if sources["orchestrator"] is None:
        operational_status = "INSUFFICIENT_SNAPSHOT_DATA"
    elif sources["approvals"] is None:
        operational_status = "GOVERNANCE_SNAPSHOT_MISSING"
    elif any(signal in stop_signals for signal in (
        "SESSION_LIMIT_REACHED", "SESSION_BUDGET_EXHAUSTED",
        "SESSION_AUDIT_INVALID", "DURABLE_STATE_AUDIT_INVALID",
        "SCHEDULER_AUDIT_INVALID",
        "APPROVAL_AUDIT_INVALID", "INDEPENDENT_REVIEW_AUDIT_INVALID",
        "PENDING_TASK_CANCELLATION",
    )):
        operational_status = "STOP_OR_HOLD"
    elif approval_counts.get("ISSUED", 0):
        operational_status = "APPROVAL_REVIEW_REQUIRED"
    else:
        operational_status = "WITHIN_REPORTED_OPERATIONAL_LIMITS"

    cycle_status = cycle.get("status", "NOT_PROVIDED")
    epistemic_status = (
        "CYCLE_ASSURANCE_BLOCKED" if cycle_status != "COMPLETE"
        else "CYCLE_RECORD_COMPLETE_NOT_SCIENTIFIC_PROOF"
    )

    missing_sources = [key for key, value in sources.items() if value is None]
    payload = {
        "schema": SCHEMA,
        "generated_at": float(timestamp),
        "source_digests": {
            key: _digest(value) for key, value in sources.items() if value is not None
        },
        "data_completeness": {
            "sources_provided": len(sources) - len(missing_sources),
            "sources_expected": len(sources),
            "missing_sources": missing_sources,
        },
        "operational": {
            "status": operational_status,
            "session_id": orchestrator.get("session_id"),
            "session_state": orchestrator.get("state", "NOT_PROVIDED"),
            "budget": {"spent": spent, "remaining": remaining},
            "durable_state": {
                "configured": bool(durable_state),
                "storage_engine": durable_state.get("storage_engine"),
                "event_count": durable_state.get("event_count"),
                "artifact_count": durable_state.get("artifact_count"),
                "audit_valid": durable_state.get("audit_valid"),
            },
            "processed_questions": len(orchestrator.get("processed_questions", [])),
            "queued_questions": len(orchestrator.get("queued_questions", [])),
            "scheduler_task_counts": task_counts,
            "active_scheduler_tasks": active_tasks,
            "pending_cancellations": pending_cancellations,
            "action_execution_counts": event_summary.get("executed_action_counts", {}),
            "blocked_action_decision_counts": event_summary.get(
                "blocked_action_decision_counts", {},
            ),
            "failed_action_counts": event_summary.get("failed_action_counts", {}),
            "event_type_counts": event_summary.get("event_type_counts", {}),
            "result_record_counts": result_record_counts,
            "stop_signals": stop_signals,
        },
        "campaign_assurance": {
            "status": cycle_status,
            "cycle_id": cycle.get("cycle_id"),
            "campaigns_expected": cycle.get("campaigns_expected"),
            "campaigns_found": cycle.get("campaigns_found"),
            "campaigns_valid": cycle.get("campaigns_valid"),
            "dossiers_complete": sum(item.get("complete") is True for item in dossiers),
            "dossiers_blocked": len(blocked_dossiers),
            "authenticated_independent_reviews": authenticated_reviews,
            "unauthenticated_independent_reviews": len(dossiers) - authenticated_reviews,
            "blocked_dossiers": blocked_dossiers,
            "cross_campaign_synthesis_ready": cycle.get(
                "cross_campaign_synthesis_ready", False,
            ),
            "solution_claim": False,
            "theorem_verified": False,
        },
        "approval_governance": {
            "record_count": len(approval_records),
            "status_counts": approval_counts,
            "audit_valid": approvals.get("audit_valid"),
        },
        "independent_review": {
            "attestation_count": len(review_records),
            "audit_valid": reviews.get("audit_valid"),
        },
        "research_learning": {
            "metrics": learning_metrics,
            "priority_recommendations": learning.get("priority_recommendations", []),
            "priority_changed_automatically": False,
            "knowledge_promoted": False,
        },
        "epistemic_assurance": {
            "status": epistemic_status,
            "cycle_complete": cycle.get("cycle_complete", False),
            "claim_promotion_performed": False,
            "scientific_truth_established": False,
        },
        "limitations": [
            "This dashboard is a read-only aggregation of supplied snapshots, not an execution controller.",
            "Missing sources are shown as missing; absence is never interpreted as a passing check.",
            "Operational status uses reported budgets, states and audit flags; it does not enforce external process or infrastructure shutdown.",
            "Cycle record completeness and digest consistency do not establish source authenticity or scientific truth.",
            "No aggregate readiness score is computed; separate operational, campaign and epistemic gates remain visible.",
        ],
    }
    payload["dashboard_digest"] = _digest(payload)
    return payload


def _read_object(path: str | Path) -> dict[str, Any]:
    with Path(path).open("r", encoding="utf-8") as stream:
        value = json.load(stream)
    if not isinstance(value, dict):
        raise TypeError(f"{path}: expected a JSON object")
    return value


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--orchestrator")
    parser.add_argument("--cycle-assurance")
    parser.add_argument("--approvals")
    parser.add_argument("--independent-reviews")
    parser.add_argument("--output", required=True)
    args = parser.parse_args(argv)
    result = build_research_assurance_dashboard(
        orchestrator_snapshot=_read_object(args.orchestrator) if args.orchestrator else None,
        cycle_assurance=_read_object(args.cycle_assurance) if args.cycle_assurance else None,
        approval_registry_snapshot=_read_object(args.approvals) if args.approvals else None,
        independent_review_snapshot=(
            _read_object(args.independent_reviews) if args.independent_reviews else None
        ),
    )
    destination = Path(args.output)
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary = destination.with_suffix(destination.suffix + ".tmp")
    temporary.write_text(
        json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8",
    )
    temporary.replace(destination)
    print(json.dumps({
        "dashboard_digest": result["dashboard_digest"],
        "operational_status": result["operational"]["status"],
        "campaign_status": result["campaign_assurance"]["status"],
        "missing_sources": result["data_completeness"]["missing_sources"],
        "output": str(destination),
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
