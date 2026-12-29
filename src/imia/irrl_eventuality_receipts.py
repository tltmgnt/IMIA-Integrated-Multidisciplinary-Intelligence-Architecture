"""Persist verified IRRL adjudication receipts in the authoritative research event log.

This adapter records review-process outcomes only. It never changes claim state,
registers evidence, or interprets a review as proof of a scientific proposition.
"""
from __future__ import annotations

from contextlib import closing
from datetime import datetime, timezone
from typing import Any

from .research_event_store import ResearchEventStore, ZERO_DIGEST, event_digest


class AdjudicationReceiptError(ValueError):
    """Raised when an IRRL outcome cannot be safely bound to a research session."""


def persist_irrl_adjudication(
    store: ResearchEventStore,
    session_id: str,
    gateway: Any,
    review_id: str,
    *,
    occurred_at: str | None = None,
) -> dict[str, Any]:
    """Append a digest-bound IRRL report, audit, and governance receipt.

    The gateway's complete local hash chain and report digest are rechecked.
    Only audited reviews with COMPLETE audit and an explicit governance decision
    are eligible. Repeating an identical request is idempotent; conflicting
    receipts for the same review fail closed.
    """
    if not isinstance(store, ResearchEventStore):
        raise TypeError("store must be the existing ResearchEventStore")
    for name, value in (("session_id", session_id), ("review_id", review_id)):
        if not isinstance(value, str) or not value.strip():
            raise AdjudicationReceiptError(f"{name} is required")
    if not callable(getattr(gateway, "verify_event_chain", None)) or not callable(
        getattr(gateway, "get_report", None)
    ):
        raise TypeError("gateway must expose IRRL chain verification and report retrieval")

    chain = gateway.verify_event_chain()
    if not isinstance(chain, dict) or chain.get("valid") is not True:
        raise AdjudicationReceiptError("IRRL event chain is invalid")
    database = getattr(gateway, "database", None)
    if not isinstance(database, str) or not database:
        raise AdjudicationReceiptError("IRRL gateway database is unavailable")

    with closing(gateway._connect()) as db:
        assignment = db.execute(
            """SELECT a.state, a.reviewer_id, a.dossier_revision, a.dossier_digest,
                      i.payload_json
               FROM irrl_assignments a JOIN irrl_invitations i USING(invitation_id)
               WHERE a.review_id=?""", (review_id,)
        ).fetchone()
        report_row = db.execute(
            "SELECT report_id, report_digest FROM irrl_reports WHERE review_id=?",
            (review_id,),
        ).fetchone()
        audit_row = db.execute(
            "SELECT audit_id, auditor_id, outcome, payload_json FROM irrl_audits WHERE review_id=?",
            (review_id,),
        ).fetchone()
        decision_row = db.execute(
            "SELECT decision_id, decision, payload_json FROM irrl_governance_decisions WHERE review_id=?",
            (review_id,),
        ).fetchone()

    if assignment is None or report_row is None or audit_row is None:
        raise AdjudicationReceiptError("review must have a report and independent audit")
    if audit_row["outcome"] != "COMPLETE":
        raise AdjudicationReceiptError("only COMPLETE independent audits can be receipted")
    if decision_row is None:
        raise AdjudicationReceiptError("review must have a governance decision")
    if assignment["state"] not in {"ACCEPTED_AS_REVIEW", "REVISION_REQUESTED"}:
        raise AdjudicationReceiptError("review is not in a terminal governance state")
    if audit_row["auditor_id"] == assignment["reviewer_id"]:
        raise AdjudicationReceiptError("reviewer cannot audit their own report")
    if decision_row["decision"] != assignment["state"]:
        raise AdjudicationReceiptError("governance decision and assignment state disagree")

    report_result = gateway.get_report(report_row["report_id"])
    report = report_result.get("report")
    report_digest = report_result.get("report_digest")
    if (not isinstance(report, dict) or report.get("review_id") != review_id
            or report_digest != report_row["report_digest"]
            or report.get("dossier_digest") != assignment["dossier_digest"]
            or report.get("dossier_revision") != assignment["dossier_revision"]):
        raise AdjudicationReceiptError("report or dossier binding failed validation")

    import json
    audit_payload = json.loads(audit_row["payload_json"])
    decision_payload = json.loads(decision_row["payload_json"])
    if audit_payload.get("report_digest") != report_digest:
        raise AdjudicationReceiptError("audit is not bound to the stored report digest")
    if decision_payload.get("decision") != decision_row["decision"]:
        raise AdjudicationReceiptError("governance receipt does not match stored decision")
    if decision_payload.get("claim_promotion") != "NOT_PERMITTED":
        raise AdjudicationReceiptError("IRRL governance cannot authorize claim promotion")

    invitation = json.loads(assignment["payload_json"])
    timestamp = occurred_at or datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    if not isinstance(timestamp, str) or not timestamp.strip():
        raise AdjudicationReceiptError("occurred_at must be a nonempty timestamp")
    payload = {
        "review_id": review_id,
        "campaign_id": invitation["campaign_id"],
        "claim_id": invitation["claim_id"],
        "source_review_request_id": invitation.get("source_review_request_id"),
        "report_id": report_row["report_id"],
        "report_digest": report_digest,
        "dossier_revision": assignment["dossier_revision"],
        "dossier_digest": assignment["dossier_digest"],
        "audit_id": audit_row["audit_id"],
        "auditor_id": audit_row["auditor_id"],
        "audit_outcome": audit_row["outcome"],
        "decision_id": decision_row["decision_id"],
        "governance_actor": decision_payload["governance_actor"],
        "governance_decision": decision_row["decision"],
        "claim_promotion": "NOT_PERMITTED",
        "claim_state_transition": "NONE",
        "evidence_promotion": "NOT_AUTHORIZED",
        "scientific_truth_established": False,
        "irrl_chain_head": chain.get("head_hash"),
        "occurred_at": timestamp,
    }

    history = store.read_events(session_id)
    existing = [
        event for event in history
        if event.get("event_type") == "IRRL_ADJUDICATION_RECEIPT_RECORDED"
        and event.get("payload", {}).get("review_id") == review_id
    ]
    if existing:
        if len(existing) == 1 and {
            key: value for key, value in existing[0]["payload"].items() if key != "occurred_at"
        } == {key: value for key, value in payload.items() if key != "occurred_at"}:
            return existing[0]
        raise AdjudicationReceiptError("conflicting or duplicate adjudication receipt exists")

    previous = history[-1]["event_digest"] if history else ZERO_DIGEST
    event = {
        "sequence": len(history),
        "event_type": "IRRL_ADJUDICATION_RECEIPT_RECORDED",
        "payload": payload,
        "previous_digest": previous,
    }
    event["event_digest"] = event_digest(event)
    store.append_event(session_id, event)
    return event
