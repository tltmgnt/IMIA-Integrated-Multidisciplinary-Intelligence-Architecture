"""Read-only, multi-layer research assurance dashboard data model and CLI."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import time
from collections import Counter
from pathlib import Path
from typing import Any


SCHEMA = "imia.research-assurance-dashboard.v2"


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
        str(record.get(key) or "UNKNOWN") for record in records
    ).items()))


def _ci_summary(
    ci: dict[str, Any] | None,
    expected_commit_sha: str | None,
) -> dict[str, Any]:
    if expected_commit_sha is not None and (
        not isinstance(expected_commit_sha, str) or not expected_commit_sha.strip()
    ):
        raise ValueError("expected_commit_sha must be a non-empty string or None")
    if ci is None:
        return {
            "status": "NOT_PROVIDED", "commit_sha": None,
            "expected_commit_sha": expected_commit_sha, "check_count": 0,
            "check_conclusion_counts": {}, "failed_checks": [], "pending_checks": [],
        }
    commit_sha = ci.get("commit_sha")
    checks = ci.get("checks", [])
    if not isinstance(commit_sha, str) or not commit_sha.strip():
        raise ValueError("ci_evidence.commit_sha must be non-empty")
    if not isinstance(checks, list) or any(not isinstance(item, dict) for item in checks):
        raise ValueError("ci_evidence.checks must be a list of objects")
    for item in checks:
        if not isinstance(item.get("name"), str) or not item["name"].strip():
            raise ValueError("each CI check must have a non-empty name")
        if not isinstance(item.get("status"), str) or not item["status"].strip():
            raise ValueError("each CI check must have a non-empty status")
    conclusions = _status_counts(checks, "conclusion")
    failed = [
        item["name"] for item in checks
        if item.get("conclusion") in {
            "failure", "cancelled", "timed_out", "action_required", "startup_failure",
        }
    ]
    pending = [
        item["name"] for item in checks
        if item.get("status") in {"queued", "in_progress", "pending"}
        or item.get("conclusion") is None
    ]
    if expected_commit_sha is None:
        status = "UNBOUND_TO_EXPECTED_COMMIT"
    elif commit_sha != expected_commit_sha:
        status = "STALE_COMMIT"
    elif failed:
        status = "FAILED"
    elif pending:
        status = "PENDING"
    elif not checks:
        status = "NO_CHECKS"
    elif all(item.get("conclusion") == "success" for item in checks):
        status = "PASSED"
    else:
        status = "INCOMPLETE"
    return {
        "status": status, "commit_sha": commit_sha,
        "expected_commit_sha": expected_commit_sha,
        "check_count": len(checks), "check_conclusion_counts": conclusions,
        "failed_checks": failed, "pending_checks": pending,
    }


def build_research_assurance_dashboard(
    *,
    orchestrator_snapshot: dict[str, Any] | None = None,
    cycle_assurance: dict[str, Any] | None = None,
    approval_registry_snapshot: dict[str, Any] | None = None,
    independent_review_snapshot: dict[str, Any] | None = None,
    m66_review_assessment: dict[str, Any] | None = None,
    m67_reproduction_assessment: dict[str, Any] | None = None,
    ci_evidence: dict[str, Any] | None = None,
    expected_commit_sha: str | None = None,
    generated_at: float | None = None,
) -> dict[str, Any]:
    """Build a read-only dashboard without deriving an aggregate readiness score."""
    sources = {
        "orchestrator": _snapshot(orchestrator_snapshot, "orchestrator_snapshot"),
        "cycle_assurance": _snapshot(cycle_assurance, "cycle_assurance"),
        "approvals": _snapshot(approval_registry_snapshot, "approval_registry_snapshot"),
        "independent_reviews": _snapshot(
            independent_review_snapshot, "independent_review_snapshot",
        ),
        "m66_review_assessment": _snapshot(m66_review_assessment, "m66_review_assessment"),
        "m67_reproduction_assessment": _snapshot(
            m67_reproduction_assessment, "m67_reproduction_assessment",
        ),
        "ci_evidence": _snapshot(ci_evidence, "ci_evidence"),
    }
    timestamp = time.time() if generated_at is None else generated_at
    if (isinstance(timestamp, bool) or not isinstance(timestamp, (int, float))
            or not math.isfinite(timestamp) or timestamp < 0):
        raise ValueError("generated_at must be a non-negative timestamp")

    orchestrator = sources["orchestrator"] or {}
    durable_state = orchestrator.get("durable_state")
    if durable_state is not None and not isinstance(durable_state, dict):
        raise ValueError("orchestrator durable_state must be an object or None")
    durable_state = durable_state or {}
    cycle = sources["cycle_assurance"] or {}
    approvals = sources["approvals"] or {}
    reviews = sources["independent_reviews"] or {}
    m66 = sources["m66_review_assessment"] or {}
    m67 = sources["m67_reproduction_assessment"] or {}
    ci = _ci_summary(sources["ci_evidence"], expected_commit_sha)

    scheduler = orchestrator.get("scheduler") or {}
    tasks = scheduler.get("tasks", []) if isinstance(scheduler, dict) else []
    if not isinstance(tasks, list) or any(not isinstance(task, dict) for task in tasks):
        raise ValueError("orchestrator scheduler.tasks must be a list of task objects")
    task_counts = _status_counts(tasks, "status")
    pending_cancellations = task_counts.get("CANCELLATION_REQUESTED", 0)
    active_tasks = sum(task_counts.get(state, 0) for state in ("SCHEDULED", "RUNNING"))

    processed_questions = orchestrator.get("processed_questions", [])
    queued_questions = orchestrator.get("queued_questions", [])
    if not isinstance(processed_questions, list) or not isinstance(queued_questions, list):
        raise ValueError("orchestrator processed_questions and queued_questions must be lists")

    remaining = orchestrator.get("remaining")
    spent = orchestrator.get("spent")
    for name, value in (("remaining", remaining), ("spent", spent)):
        if value is not None and (
            isinstance(value, bool) or not isinstance(value, (int, float))
            or not math.isfinite(value)
        ):
            raise ValueError(f"orchestrator {name} budget must be numeric")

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
    if any(not isinstance(item.get("errors", []), list) for item in dossiers):
        raise ValueError("dossier errors must be lists")
    blocked_dossiers = [
        {
            "problem_id": item.get("problem_id"),
            "run_id": item.get("run_id"),
            "errors": list(item.get("errors", [])),
        }
        for item in dossiers if item.get("complete") is not True
    ]
    authenticated_reviews = sum(
        item.get("independent_review_authenticated") is True for item in dossiers
    )
    expected_campaigns = cycle.get("campaigns_expected")
    found_campaigns = cycle.get("campaigns_found")
    valid_campaigns = cycle.get("campaigns_valid")
    for name, value in (
        ("campaigns_found", found_campaigns), ("campaigns_valid", valid_campaigns),
    ):
        if value is not None and (
            isinstance(value, bool) or not isinstance(value, int) or value < 0
        ):
            raise ValueError(f"cycle assurance {name} must be a non-negative integer")
    dossiers_complete = sum(item.get("complete") is True for item in dossiers)
    cycle_complete = (
        cycle.get("status") == "COMPLETE"
        and cycle.get("cycle_complete") is True
        and isinstance(expected_campaigns, int)
        and not isinstance(expected_campaigns, bool)
        and expected_campaigns > 0
        and found_campaigns == expected_campaigns
        and valid_campaigns == expected_campaigns
        and len(dossiers) == expected_campaigns
        and dossiers_complete == expected_campaigns
        and cycle.get("cross_campaign_synthesis_ready") is True
    )

    event_summary = orchestrator.get("event_summary", {})
    if not isinstance(event_summary, dict):
        raise TypeError("orchestrator event_summary must be an object")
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
    learning_outcomes = learning.get("outcomes", [])
    if not isinstance(learning_metrics, dict):
        raise TypeError("research_learning.metrics must be an object")
    if not isinstance(learning_outcomes, list) or any(
        not isinstance(item, dict) for item in learning_outcomes
    ):
        raise ValueError("research_learning.outcomes must be a list of objects")
    evidence_lineage = [{
        key: item.get(key) for key in (
            "outcome_id", "forecast_id", "status", "evidence_ref",
            "evidence_source_id", "evidence_digest", "evidence_verified",
            "evidence_verification_status", "outcome_digest",
        )
    } for item in learning_outcomes]
    calculated_unverified = sum(
        item.get("evidence_verified") is not True for item in learning_outcomes
    )
    calculated_verified = len(learning_outcomes) - calculated_unverified
    unverified_count = learning_metrics.get(
        "unverified_outcome_count", calculated_unverified,
    )
    verified_count = learning_metrics.get(
        "verified_outcome_count", calculated_verified,
    )
    outcome_count = learning_metrics.get("outcome_count", len(learning_outcomes))
    for name, value in (
        ("unverified_outcome_count", unverified_count),
        ("verified_outcome_count", verified_count),
        ("outcome_count", outcome_count),
    ):
        if isinstance(value, bool) or not isinstance(value, int) or value < 0:
            raise ValueError(f"research learning {name} must be a non-negative integer")
    if (
        unverified_count != calculated_unverified
        or verified_count != calculated_verified
        or outcome_count != len(learning_outcomes)
    ):
        raise ValueError("research learning counts do not match retained outcome lineage")
    if unverified_count:
        evidence_status = "UNVERIFIED_OUTCOMES_PRESENT"
    elif outcome_count:
        evidence_status = "ALL_RETAINED_OUTCOMES_VERIFIED"
    else:
        evidence_status = "NO_OUTCOMES"

    m66_verified = (
        m66.get("independent_review_attestations_verified") is True
        and m66.get("reviewer_identity_authenticated") is True
    )
    m67_verified = m67.get("independent_execution_verified") is True
    m66_status = (
        "REPORTED_VERIFIED" if sources["m66_review_assessment"] is not None and m66_verified
        else "NOT_PROVIDED" if sources["m66_review_assessment"] is None
        else "NOT_VERIFIED"
    )
    m67_status = (
        "REPORTED_VERIFIED" if sources["m67_reproduction_assessment"] is not None and m67_verified
        else "NOT_PROVIDED" if sources["m67_reproduction_assessment"] is None
        else "NOT_VERIFIED"
    )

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
    elif stop_signals:
        operational_status = "STOP_OR_HOLD"
    elif approval_counts.get("ISSUED", 0):
        operational_status = "APPROVAL_REVIEW_REQUIRED"
    else:
        operational_status = "WITHIN_REPORTED_OPERATIONAL_LIMITS"

    if not cycle_complete:
        epistemic_status = "CYCLE_ASSURANCE_INCOMPLETE"
    elif m66_status != "REPORTED_VERIFIED":
        epistemic_status = "M66_REVIEW_NOT_REPORTED_VERIFIED"
    elif m67_status != "REPORTED_VERIFIED":
        epistemic_status = "M67_REPRODUCTION_NOT_REPORTED_VERIFIED"
    elif evidence_status == "UNVERIFIED_OUTCOMES_PRESENT":
        epistemic_status = "UNVERIFIED_RESEARCH_OUTCOMES"
    else:
        epistemic_status = "ASSURANCE_INPUTS_REPORTED_COMPLETE_NOT_SCIENTIFIC_PROOF"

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
        "ci_verification": ci,
        "operational": {
            "status": operational_status,
            "session_id": orchestrator.get("session_id"),
            "session_state": orchestrator.get("state", "NOT_PROVIDED"),
            "budget": {"spent": spent, "remaining": remaining},
            "processed_questions": len(processed_questions),
            "queued_questions": len(queued_questions),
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
            "status": cycle.get("status", "NOT_PROVIDED"),
            "cycle_id": cycle.get("cycle_id"),
            "cycle_complete": cycle_complete,
            "campaigns_expected": expected_campaigns,
            "campaigns_found": found_campaigns,
            "campaigns_valid": valid_campaigns,
            "dossiers_complete": dossiers_complete,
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
        "durable_state": {
            "configured": bool(durable_state),
            "storage_engine": durable_state.get("storage_engine"),
            "event_count": durable_state.get("event_count"),
            "artifact_count": durable_state.get("artifact_count"),
            "audit_valid": durable_state.get("audit_valid"),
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
        "m66_review_assessment": {
            "status": m66_status,
            "reported_status": m66.get("status", "NOT_PROVIDED"),
            "dashboard_independently_verified": False,
        },
        "m67_reproduction_assessment": {
            "status": m67_status,
            "reported_status": m67.get("status", "NOT_PROVIDED"),
            "dashboard_independently_verified": False,
        },
        "research_learning": {
            "metrics": learning_metrics,
            "priority_recommendations": learning.get("priority_recommendations", []),
            "priority_overrides": learning.get("priority_overrides", {}),
            "evidence_verification_status": evidence_status,
            "evidence_lineage": evidence_lineage,
            "priority_changed_automatically": False,
            "knowledge_promoted": False,
        },
        "epistemic_assurance": {
            "status": epistemic_status,
            "evidence_verification_status": evidence_status,
            "m66_review_status": m66_status,
            "m67_reproduction_status": m67_status,
            "claim_promotion_performed": False,
            "scientific_truth_established": False,
        },
        "limitations": [
            (
                "This dashboard is a read-only aggregation of supplied snapshots, "
                "not an execution controller."
            ),
            (
                "Missing sources are shown as missing; absence is never interpreted "
                "as a passing check."
            ),
            (
                "CI is reported as passing only when all supplied checks succeed "
                "for the exact expected commit SHA."
            ),
            (
                "M66/M67 assessment flags are displayed as reported snapshots; "
                "this dashboard does not independently verify their signatures."
            ),
            (
                "Operational status uses reported budgets, states and audit flags; "
                "it does not enforce external process or infrastructure shutdown."
            ),
            (
                "Durable storage audit status verifies the stored event/artifact ledger, "
                "not full process restoration or scientific correctness."
            ),
            (
                "Cycle record completeness and digest consistency do not establish "
                "source authenticity or scientific truth."
            ),
            (
                "No aggregate readiness score is computed; operational, campaign, "
                "governance, CI and epistemic gates remain visible separately."
            ),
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
    parser.add_argument("--m66-review-assessment")
    parser.add_argument("--m67-reproduction-assessment")
    parser.add_argument("--ci-evidence")
    parser.add_argument("--expected-commit-sha")
    parser.add_argument("--output", required=True)
    args = parser.parse_args(argv)
    result = build_research_assurance_dashboard(
        orchestrator_snapshot=_read_object(args.orchestrator) if args.orchestrator else None,
        cycle_assurance=_read_object(args.cycle_assurance) if args.cycle_assurance else None,
        approval_registry_snapshot=_read_object(args.approvals) if args.approvals else None,
        independent_review_snapshot=(
            _read_object(args.independent_reviews) if args.independent_reviews else None
        ),
        m66_review_assessment=(
            _read_object(args.m66_review_assessment) if args.m66_review_assessment else None
        ),
        m67_reproduction_assessment=(
            _read_object(args.m67_reproduction_assessment)
            if args.m67_reproduction_assessment else None
        ),
        ci_evidence=_read_object(args.ci_evidence) if args.ci_evidence else None,
        expected_commit_sha=args.expected_commit_sha,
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
        "ci_status": result["ci_verification"]["status"],
        "epistemic_status": result["epistemic_assurance"]["status"],
        "missing_sources": result["data_completeness"]["missing_sources"],
        "output": str(destination),
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
