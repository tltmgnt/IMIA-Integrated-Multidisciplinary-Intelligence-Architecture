"""Thin W8.6 bridge for the mainline research orchestrator."""
from __future__ import annotations

from typing import Any

from imia.approval_registry import ApprovalRegistry, approval_request_digest
from imia.research_learning import ResearchLearningLedger, canonical_digest


class ResearchLearningAdapter:
    """Attach evidence learning and host-authorized ranking adjustments to sessions."""

    def __init__(self, orchestrator: Any, ledger: ResearchLearningLedger,
                 approvals: ApprovalRegistry) -> None:
        if not callable(getattr(orchestrator, "_get", None)) or not callable(
            getattr(orchestrator, "_record", None)
        ):
            raise TypeError("orchestrator must expose the mainline session and audit interface")
        if not isinstance(ledger, ResearchLearningLedger):
            raise TypeError("ledger must be a ResearchLearningLedger")
        if not isinstance(approvals, ApprovalRegistry):
            raise TypeError("approvals must be an ApprovalRegistry")
        self.orchestrator, self.ledger, self.approvals = orchestrator, ledger, approvals
        attach = getattr(orchestrator, "attach_research_learning_adapter", None)
        if callable(attach):
            attach(self)

    def register_forecast(self, **forecast: Any) -> dict[str, Any]:
        session = self.orchestrator._get(forecast.get("session_id"))
        record = self.ledger.register_forecast(**forecast)
        self.orchestrator._record(session, "LEARNING_FORECAST_REGISTERED", {
            "forecast_id": record["forecast_id"], "forecast_digest": record["forecast_digest"],
            "candidate_id": record["candidate_id"], "question_id": record["question_id"],
        })
        return record

    def record_outcome(self, **outcome: Any) -> dict[str, Any]:
        forecast = self.ledger.forecasts.get(outcome.get("forecast_id"))
        if forecast is None:
            raise KeyError(f"unknown forecast: {outcome.get('forecast_id')}")
        session = self.orchestrator._get(forecast.session_id)
        record = self.ledger.record_outcome(**outcome)
        self.orchestrator._record(session, "LEARNING_OUTCOME_RECORDED", {
            "outcome_id": record["outcome_id"], "forecast_id": record["forecast_id"],
            "outcome_digest": record["outcome_digest"],
            "evidence_digest": record["evidence_digest"],
            "evidence_verification_status": record["evidence_verification_status"],
        })
        return record

    def report(self, session_id: str) -> dict[str, Any]:
        self.orchestrator._get(session_id)
        return self.ledger.report(session_id)

    def priority_overrides_for_session(self, session_id: str) -> dict[str, float]:
        self.orchestrator._get(session_id)
        return self.ledger.priority_overrides_for_session(session_id)

    def approve_priority_adjustment(self, *, session_id: str, action: str,
                                    adjustment: float, approver_id: str, reason: str,
                                    approved_at: float, expires_at: float) -> dict[str, Any]:
        """Consume a one-time, host-authorized approval before applying an adjustment."""
        session = self.orchestrator._get(session_id)
        report_digest = canonical_digest(self.ledger.report(session_id))
        envelope = {
            "schema": "imia.research-learning-priority-approval.v1",
            "session_id": session_id, "action": action, "adjustment": adjustment,
            "report_digest": report_digest, "approver_id": approver_id,
            "reason_digest": canonical_digest(reason),
        }
        request_digest = approval_request_digest(envelope)
        issued = self.approvals.issue(
            request_digest=request_digest, approver_id=approver_id, reason=reason,
            issued_at=approved_at, expires_at=expires_at,
        )
        consumed = self.approvals.consume(
            issued["approval_id"], request_digest=request_digest,
            consumer_id="research-learning-adapter", now=approved_at,
        )
        if consumed.get("allowed") is not True:
            self.orchestrator._record(session, "LEARNING_PRIORITY_APPROVAL_REJECTED", {
                "approval_id": issued["approval_id"],
                "decision": consumed.get("decision", "APPROVAL_DENIED"),
                "request_digest": request_digest,
            })
            raise PermissionError(consumed.get("decision", "approval denied"))
        try:
            applied = self.ledger._apply_priority_override(
                session_id, action, adjustment,
                approval_record_id=issued["approval_id"],
                approval_request_digest=request_digest, approver_id=approver_id,
                reason_digest=envelope["reason_digest"], report_digest=report_digest,
                approved_at=approved_at,
            )
        except Exception as exc:
            self.orchestrator._record(
                session, "LEARNING_PRIORITY_APPROVAL_CONSUMED_NOT_APPLIED", {
                    "approval_id": issued["approval_id"], "request_digest": request_digest,
                    "error_type": type(exc).__name__,
                },
            )
            raise
        self.orchestrator._record(session, "LEARNING_PRIORITY_ADJUSTMENT_APPLIED", {
            "approval_id": issued["approval_id"], "request_digest": request_digest,
            "adjustment_digest": applied["adjustment_digest"],
            "action": action, "adjustment": adjustment,
        })
        return {
            "approval": issued, "consumption": consumed, "adjustment": applied,
            "priority_overrides": self.ledger.priority_overrides_for_session(session_id),
            "knowledge_promoted": False, "scientific_truth_established": False,
        }

    def snapshot(self, session_id: str) -> dict[str, Any]:
        base = self.orchestrator.snapshot(session_id)
        base["research_learning"] = self.ledger.report(session_id)
        base["approval_registry"] = self.approvals.snapshot()
        base["learning_audit_valid"] = self.orchestrator.audit_is_valid(session_id)
        base["knowledge_promoted"] = False
        base["scientific_truth_established"] = False
        return base
