"""Read-only research assurance dashboard for the mainline orchestrator."""

from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
import math
from pathlib import Path
import time
from typing import Any

SCHEMA = "imia.research-assurance-dashboard.v1"


def _canonical(value: Any) -> bytes:
    return json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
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


def _counts(records: list[dict[str, Any]], key: str) -> dict[str, int]:
    return dict(sorted(Counter(str(record.get(key, "UNKNOWN")) for record in records).items()))


def build_research_assurance_dashboard(
    *,
    orchestrator_snapshot: dict[str, Any] | None = None,
    cycle_assurance: dict[str, Any] | None = None,
    approval_registry_snapshot: dict[str, Any] | None = None,
    independent_review_snapshot: dict[str, Any] | None = None,
    scheduler_snapshot: dict[str, Any] | None = None,
    research_learning_snapshot: dict[str, Any] | None = None,
    generated_at: float | None = None,
) -> dict[str, Any]:
    """Build a read-only view; missing evidence is visible and never counted as a pass."""
    sources = {
        "orchestrator": _snapshot(orchestrator_snapshot, "orchestrator_snapshot"),
        "cycle_assurance": _snapshot(cycle_assurance, "cycle_assurance"),
        "approvals": _snapshot(approval_registry_snapshot, "approval_registry_snapshot"),
        "independent_reviews": _snapshot(
            independent_review_snapshot, "independent_review_snapshot"
        ),
        "scheduler": _snapshot(scheduler_snapshot, "scheduler_snapshot"),
        "research_learning": _snapshot(
            research_learning_snapshot, "research_learning_snapshot"
        ),
    }
    timestamp = time.time() if generated_at is None else generated_at
    if (
        isinstance(timestamp, bool)
        or not isinstance(timestamp, (int, float))
        or not math.isfinite(timestamp)
        or timestamp < 0
    ):
        raise ValueError("generated_at must be a non-negative timestamp")

    orchestrator = sources["orchestrator"] or {}
    cycle = sources["cycle_assurance"] or {}
    approvals = sources["approvals"] or {}
    reviews = sources["independent_reviews"] or {}
    scheduler = sources["scheduler"] or {}
    learning = sources["research_learning"] or {}

    queue = orchestrator.get("queued_questions", [])
    processed = orchestrator.get("processed_questions", [])
    results = orchestrator.get("results", [])
    if not isinstance(queue, list) or not isinstance(processed, list):
        raise ValueError("orchestrator question collections must be lists")
    if not isinstance(results, list) or any(not isinstance(item, dict) for item in results):
        raise ValueError("orchestrator results must be a list of objects")

    events = orchestrator.get("events", [])
    if not isinstance(events, list) or any(not isinstance(item, dict) for item in events):
        raise ValueError("orchestrator events must be a list of objects")
    event_types = _counts(events, "event_type")
    action_counts = Counter()
    blocked_counts = Counter()
    failed_counts = Counter()
    for event in events:
        event_type = event.get("event_type")
        payload = event.get("payload", {})
        if not isinstance(payload, dict):
            raise ValueError("orchestrator event payloads must be objects")
        action = payload.get("action")
        if event_type == "ACTION_EXECUTED" and isinstance(action, str):
            action_counts[action] += 1
        elif event_type == "ACTION_BLOCKED" and isinstance(action, str):
            blocked_counts[str(payload.get("decision", "UNKNOWN"))] += 1
        elif event_type == "ADAPTER_FAILED" and isinstance(action, str):
            failed_counts[action] += 1

    result_counts = Counter(str(item.get("record_type", "UNKNOWN")) for item in results)
    remaining = orchestrator.get("remaining")
    spent = orchestrator.get("spent")
    for name, value in (("remaining", remaining), ("spent", spent)):
        if value is not None and (
            isinstance(value, bool)
            or not isinstance(value, (int, float))
            or not math.isfinite(value)
            or value < 0
        ):
            raise ValueError(f"orchestrator {name} budget must be non-negative and finite")

    approval_records = approvals.get("records", [])
    review_records = reviews.get("records", [])
    tasks = scheduler.get("tasks", [])
    for name, records in (
        ("approval registry records", approval_records),
        ("independent review records", review_records),
        ("scheduler tasks", tasks),
    ):
        if not isinstance(records, list) or any(not isinstance(item, dict) for item in records):
            raise ValueError(f"{name} must be a list of objects")
    approval_counts = _counts(approval_records, "status")
    task_counts = _counts(tasks, "status")
    pending_cancellations = task_counts.get("CANCELLATION_REQUESTED", 0)

    dossiers = cycle.get("dossiers", [])
    if not isinstance(dossiers, list) or any(not isinstance(item, dict) for item in dossiers):
        raise ValueError("cycle assurance dossiers must be a list of objects")
    blocked_dossiers = [
        {
            "problem_id": item.get("problem_id"),
            "run_id": item.get("run_id"),
            "errors": list(item.get("errors", [])),
        }
        for item in dossiers
        if item.get("complete") is not True
    ]
    authenticated_reviews = sum(
        item.get("independent_review_authenticated") is True for item in dossiers
    )

    stop_signals = []
    if orchestrator.get("state") == "LIMIT_REACHED":
        stop_signals.append("SESSION_LIMIT_REACHED")
    if remaining is not None and remaining <= 0:
        stop_signals.append("SESSION_BUDGET_EXHAUSTED")
    if orchestrator.get("audit_valid") is False:
        stop_signals.append("SESSION_AUDIT_INVALID")
    if approvals.get("audit_valid") is False:
        stop_signals.append("APPROVAL_AUDIT_INVALID")
    if reviews.get("audit_valid") is False:
        stop_signals.append("INDEPENDENT_REVIEW_AUDIT_INVALID")
    if scheduler.get("audit_valid") is False:
        stop_signals.append("SCHEDULER_AUDIT_INVALID")
    if pending_cancellations:
        stop_signals.append("PENDING_TASK_CANCELLATION")

    if sources["orchestrator"] is None:
        operational_status = "INSUFFICIENT_SNAPSHOT_DATA"
    elif sources["approvals"] is None:
        operational_status = "GOVERNANCE_SNAPSHOT_MISSING"
    elif stop_signals:
        operational_status = "STOP_OR_HOLD"
    elif approval_counts.get("ISSUED", 0):
        operational_status = "APPROVAL_REVIEW_REQUIRED"
    else:
        operational_status = "WITHIN_REPORTED_OPERATIONAL_LIMITS"

    cycle_status = cycle.get("status", "NOT_PROVIDED")
    epistemic_status = (
        "CYCLE_ASSURANCE_BLOCKED"
        if cycle_status != "COMPLETE"
        else "CYCLE_RECORD_COMPLETE_NOT_SCIENTIFIC_PROOF"
    )
    learning_metrics = learning.get("metrics", {})
    if not isinstance(learning_metrics, dict):
        raise ValueError("research_learning.metrics must be an object")

    missing_sources = [name for name, value in sources.items() if value is None]
    payload = {
        "schema": SCHEMA,
        "generated_at": float(timestamp),
        "source_digests": {
            name: _digest(value) for name, value in sources.items() if value is not None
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
            "processed_questions": len(processed),
            "queued_questions": len(queue),
            "scheduler_task_counts": task_counts,
            "pending_cancellations": pending_cancellations,
            "action_execution_counts": dict(sorted(action_counts.items())),
            "blocked_action_decision_counts": dict(sorted(blocked_counts.items())),
            "failed_action_counts": dict(sorted(failed_counts.items())),
            "event_type_counts": event_types,
            "result_record_counts": dict(sorted(result_counts.items())),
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
                "cross_campaign_synthesis_ready", False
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
            "This dashboard is a read-only aggregation of supplied snapshots.",
            "Missing sources are shown as missing; absence is never interpreted as a pass.",
            "Reported status does not enforce process shutdown or revoke permissions.",
            "Cycle completeness and digest consistency do not establish source authenticity or scientific truth.",
            "No aggregate readiness score is computed.",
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
    parser.add_argument("--scheduler")
    parser.add_argument("--research-learning")
    parser.add_argument("--output", required=True)
    args = parser.parse_args(argv)
    result = build_research_assurance_dashboard(
        orchestrator_snapshot=_read_object(args.orchestrator) if args.orchestrator else None,
        cycle_assurance=_read_object(args.cycle_assurance) if args.cycle_assurance else None,
        approval_registry_snapshot=_read_object(args.approvals) if args.approvals else None,
        independent_review_snapshot=(
            _read_object(args.independent_reviews) if args.independent_reviews else None
        ),
        scheduler_snapshot=_read_object(args.scheduler) if args.scheduler else None,
        research_learning_snapshot=(
            _read_object(args.research_learning) if args.research_learning else None
        ),
    )
    destination = Path(args.output)
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary = destination.with_suffix(destination.suffix + ".tmp")
    temporary.write_text(
        json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8"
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
