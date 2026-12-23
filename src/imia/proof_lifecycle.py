"""Milestone 34: auditable proof lifecycle and temporal revalidation ledger."""
from __future__ import annotations
from datetime import datetime
from hashlib import sha256
import json
from typing import Any, Mapping
from imia.proof_dependency_impact import analyze_proof_dependency_impact
from imia.proof_registry import ProofRegistry

LIFECYCLE_STATES = frozenset({"CURRENT", "REVALIDATION_REQUIRED", "REVALIDATION_IN_PROGRESS", "REVALIDATED", "SUPERSEDED", "REVALIDATION_FAILED", "INDETERMINATE"})
TERMINAL_RESULTS = frozenset({"REVALIDATED", "REVALIDATION_FAILED", "INDETERMINATE"})

def _canonical(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)

def _hash(value: Any) -> str:
    return sha256(_canonical(value).encode("utf-8")).hexdigest()

def _timestamp(value: Any, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} must be an ISO-8601 timestamp")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError(f"{field} must be an ISO-8601 timestamp") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError(f"{field} must include a timezone")
    return parsed.isoformat()

class ProofLifecycleLedger:
    """Append-only event, transition, snapshot, and revalidation queue ledger."""
    def __init__(self) -> None:
        self._events: dict[str, dict[str, Any]] = {}
        self._event_order: list[str] = []
        self._queue: dict[str, dict[str, Any]] = {}
        self._history: dict[str, list[dict[str, Any]]] = {}
        self._snapshots: dict[str, list[dict[str, Any]]] = {}

    @staticmethod
    def _normalize_event(event: Mapping[str, Any]) -> dict[str, Any]:
        if not isinstance(event, Mapping):
            raise TypeError("event must be a mapping")
        required = ("event_id", "entity_type", "entity_id", "change_kind", "new_digest", "occurred_at", "detected_at", "provenance")
        if any(not isinstance(event.get(k), str) or not event[k].strip() for k in required):
            raise ValueError("event requires non-empty identity, change, timestamp, and provenance fields")
        item = {k: event[k].strip() for k in required}
        item["occurred_at"] = _timestamp(item["occurred_at"], "occurred_at")
        item["detected_at"] = _timestamp(item["detected_at"], "detected_at")
        item["old_digest"] = event.get("old_digest")
        item["reason"] = str(event.get("reason", "")).strip()
        return {"event": item, "impact_change": {
            "change_id": item["event_id"], "entity_type": item["entity_type"],
            "entity_id": item["entity_id"], "change_kind": item["change_kind"],
            "old_digest": item["old_digest"], "new_digest": item["new_digest"],
            "reason": item["reason"]}}

    def _transition(self, target_id: str, state: str, *, at: str, event_id: str | None, reason: str) -> None:
        if state not in LIFECYCLE_STATES:
            raise ValueError("unsupported lifecycle state")
        history = self._history.setdefault(target_id, [])
        previous = history[-1]["state"] if history else "CURRENT"
        if previous == state and history:
            return
        history.append({"sequence": len(history)+1, "from_state": previous, "state": state,
                        "at": at, "event_id": event_id, "reason": reason})

    def process_change(self, registry: ProofRegistry, event: Mapping[str, Any],
                       *, impact_analysis: Mapping[str, Any] | None = None) -> dict[str, Any]:
        normalized = self._normalize_event(event)
        item, change = normalized["event"], normalized["impact_change"]
        event_id, payload_digest = item["event_id"], _hash(item)
        if event_id in self._events:
            prior = self._events[event_id]
            if prior["event_digest"] != payload_digest:
                raise ValueError("event_id already exists with different content")
            return {"status": "DUPLICATE_EVENT_NOOP", "event_id": event_id,
                    "event_digest": payload_digest, "queue_ids": list(prior["queue_ids"]),
                    "impact_analysis_sha256": prior["impact_analysis_sha256"]}
        report = dict(impact_analysis) if impact_analysis is not None else analyze_proof_dependency_impact(registry, changes=[change])
        if not isinstance(report.get("analysis_sha256"), str):
            raise ValueError("impact analysis must include analysis_sha256")
        if report.get("status") not in {"IMPACT_ANALYSIS_COMPLETE", "IMPACT_ANALYSIS_HAS_CYCLES"}:
            raise ValueError("impact analysis is not complete")
        targets = []
        for field in ("impacted_claim_ids", "impacted_formal_check_ids", "impacted_axiom_audit_ids", "impacted_reproduction_ids"):
            targets.extend((field, str(value)) for value in report.get(field, []))
        targets = sorted(set(targets))
        queue_ids = []
        for category, target in targets:
            qid = _hash({"event_id": event_id, "category": category, "target_id": target,
                         "impact_digest": report["analysis_sha256"]})
            queue_ids.append(qid)
            if qid not in self._queue:
                self._queue[qid] = {"queue_id": qid, "event_id": event_id,
                    "target_category": category, "target_id": target,
                    "impact_analysis_sha256": report["analysis_sha256"],
                    "affected_evidence_ids": [target] if category != "impacted_claim_ids" else [],
                    "state": "REVALIDATION_REQUIRED", "created_at": item["detected_at"],
                    "occurred_at": item["occurred_at"], "provenance": item["provenance"],
                    "reason": item["reason"] or "registered dependency change", "result_digest": None}
                self._transition(qid, "REVALIDATION_REQUIRED", at=item["detected_at"],
                                 event_id=event_id, reason=self._queue[qid]["reason"])
        record = {"event": item, "event_digest": payload_digest,
                  "impact_analysis_sha256": report["analysis_sha256"],
                  "impact_summary": {f: sorted(report.get(f, [])) for f in
                      ("impacted_claim_ids", "impacted_formal_check_ids", "impacted_axiom_audit_ids", "impacted_reproduction_ids")},
                  "queue_ids": sorted(queue_ids)}
        self._events[event_id] = record
        self._event_order.append(event_id)
        self._event_order.sort(key=lambda k: (self._events[k]["event"]["occurred_at"], k))
        for category, target in targets:
            self._snapshots.setdefault(category+":"+target, []).append({
                "event_id": event_id, "event_digest": payload_digest,
                "occurred_at": item["occurred_at"], "detected_at": item["detected_at"],
                "impact_analysis_sha256": report["analysis_sha256"],
                "historical_claim_state_preserved": True})
        return {"status": report["status"], "event_id": event_id, "event_digest": payload_digest,
                "impact_analysis_sha256": report["analysis_sha256"], "queue_ids": sorted(queue_ids),
                "impacted_targets": [{"category": c, "target_id": t} for c, t in targets]}

    def start(self, queue_id: str, *, at: str, actor: str) -> dict[str, Any]:
        at = _timestamp(at, "at")
        if not isinstance(actor, str) or not actor.strip():
            raise ValueError("actor is required")
        item = self._queue.get(queue_id)
        if item is None:
            raise ValueError("unknown queue_id")
        if item["state"] != "REVALIDATION_REQUIRED":
            raise ValueError("only required tasks can be started")
        item.update({"state": "REVALIDATION_IN_PROGRESS", "started_by": actor.strip()})
        self._transition(queue_id, item["state"], at=at, event_id=item["event_id"], reason="revalidation explicitly started")
        return dict(item)

    def complete(self, queue_id: str, *, outcome: str, at: str, result_digest: str,
                 reviewer: str, rationale: str) -> dict[str, Any]:
        at = _timestamp(at, "at")
        if outcome not in TERMINAL_RESULTS:
            raise ValueError("outcome must be REVALIDATED, REVALIDATION_FAILED, or INDETERMINATE")
        if not isinstance(result_digest, str) or len(result_digest) != 64 or any(c not in "0123456789abcdef" for c in result_digest.lower()):
            raise ValueError("result_digest must be a SHA-256 hex digest")
        if not isinstance(reviewer, str) or not reviewer.strip() or not isinstance(rationale, str) or not rationale.strip():
            raise ValueError("reviewer and rationale are required")
        item = self._queue.get(queue_id)
        if item is None:
            raise ValueError("unknown queue_id")
        if item["state"] != "REVALIDATION_IN_PROGRESS":
            raise ValueError("task must be in progress before completion")
        item.update({"state": outcome, "completed_at": at, "result_digest": result_digest,
                     "reviewer": reviewer.strip(), "rationale": rationale.strip()})
        self._transition(queue_id, outcome, at=at, event_id=item["event_id"], reason=rationale.strip())
        return dict(item)

    def supersede(self, queue_id: str, *, at: str, reason: str) -> dict[str, Any]:
        at = _timestamp(at, "at")
        if not isinstance(reason, str) or not reason.strip():
            raise ValueError("reason is required")
        item = self._queue.get(queue_id)
        if item is None:
            raise ValueError("unknown queue_id")
        if item["state"] in {"REVALIDATED", "SUPERSEDED"}:
            raise ValueError("completed or superseded task cannot be superseded")
        item.update({"state": "SUPERSEDED", "superseded_at": at, "supersession_reason": reason.strip()})
        self._transition(queue_id, "SUPERSEDED", at=at, event_id=item["event_id"], reason=reason.strip())
        return dict(item)

    def queue(self, *, state: str | None = None) -> list[dict[str, Any]]:
        return sorted([dict(v) for v in self._queue.values() if state is None or v["state"] == state],
                      key=lambda v: (v["occurred_at"], v["queue_id"]))

    def event_history(self) -> list[dict[str, Any]]:
        return [json.loads(_canonical(self._events[k])) for k in self._event_order]

    def transition_history(self, queue_id: str) -> list[dict[str, Any]]:
        if queue_id not in self._queue:
            raise ValueError("unknown queue_id")
        return [dict(x) for x in self._history.get(queue_id, [])]

    def snapshots(self, target_category: str, target_id: str) -> list[dict[str, Any]]:
        return [dict(x) for x in self._snapshots.get(target_category+":"+target_id, [])]

    def report(self) -> dict[str, Any]:
        body = {"events": self.event_history(), "queue": self.queue()}
        body["ledger_digest"] = _hash(body)
        return body
