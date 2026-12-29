from datetime import datetime, timezone
import hashlib

import pytest

from imia.campaign_evidence_registry import CampaignEvidenceRegistry
from imia.evidence import EvidenceRecord
from imia.eventuality_ingest import persist_assessment, request_evidence_review
from imia.independent_review_gateway import IndependentReviewGateway
from imia.irrl_eventuality_receipts import (
    AdjudicationReceiptError,
    persist_irrl_adjudication,
)
from imia.proof_registry import Claim, ProofRegistry
from imia.research_event_store import ResearchEventStore


SOURCE_BYTES = b"p cnf 2 1\\n1 -2 0\\n"


def make_complete_review(tmp_path, *, audit_outcome="COMPLETE", governance=True):
    proof = ProofRegistry(claims=[
        Claim("claim-1", "A bounded SAT experiment claim", "UNDER_REVIEW",
              evidence_ids=("ev-1",), provenance=("source:fixture",))
    ])
    registry = CampaignEvidenceRegistry(proof)
    registry.register_evidence(EvidenceRecord(
        evidence_id="ev-1", source_id="fixture-source",
        locator="https://example.invalid/artifact.json",
        evidence_type="computational-output",
        collected_at=datetime.now(timezone.utc).isoformat(),
        method="independent-artifact-ingestion",
        description="Synthetic fixture; not proof of a mathematical claim",
    ))
    store = ResearchEventStore(tmp_path / "research-events.sqlite")
    report = {
        "schema": "imia-cnf-eventuality-assessment-v1",
        "status": "ASSESSED", "input_sha256": hashlib.sha256(SOURCE_BYTES).hexdigest(),
        "canonical_sha256": "b" * 64,
        "events": [{"event_id": "E001", "evidence": ["variables=2"]}],
        "parse_error": None, "candidate_only": True,
        "evidence_promotion": "NOT_AUTHORIZED",
    }
    assessment = persist_assessment(store, "session-1", report, source_bytes=SOURCE_BYTES)
    request = request_evidence_review(
        store, "session-1", assessment["payload"]["assessment_id"],
        registry, "claim-1", ["ev-1"], requested_by="researcher-1",
        rationale="Request independent review.",
    )
    gateway = IndependentReviewGateway(
        tmp_path / "irrl.sqlite", proof, registry
    )
    invitation = gateway.create_invitation_from_evidence_review_request(
        research_event_store=store, session_id="session-1",
        review_request_id=request["payload"]["review_request_id"],
        invitation_id="invite-1", campaign_id="p-vs-np",
        authors=("author-1",), scope=("sat_witness_review",),
    )
    gateway.register_reviewer(
        reviewer_id="reviewer-1", expertise=("sat_witness_review",),
        identity_assurance="SELF_ATTESTED", conflict_declaration="DECLARED_NONE",
    )
    assignment = gateway.assign(
        review_id="review-1", invitation_id=invitation["invitation_id"],
        reviewer_id="reviewer-1",
    )
    submitted = gateway.submit_report(
        report_id="report-1", review_id="review-1", reviewer_id="reviewer-1",
        dossier_revision=assignment["dossier_revision"],
        dossier_digest=assignment["dossier_digest"],
        scope=("sat_witness_review",),
        findings=({"finding_id": "finding-1", "evidence_ids": ["ev-1"],
                   "description": "Reviewed bounded artifact."},),
        build_outcome="REPRODUCED", experiment_outcome="NOT_RUN",
        mathematical_assessment="NOT_ASSESSED",
        conclusion="Scoped artifact review completed.",
        limitations=("No asymptotic theorem is established.",),
    )
    gateway.record_independent_audit(
        audit_id="audit-1", review_id="review-1", auditor_id="auditor-1",
        report_digest=submitted["report_digest"], outcome=audit_outcome,
        findings=("Report digest and evidence references checked.",),
    )
    if governance:
        gateway.record_governance_decision(
            decision_id="decision-1", review_id="review-1",
            governance_actor="governor-1", decision="ACCEPTED_AS_REVIEW",
            rationale="Review and audit complete.",
        )
    return store, gateway


def test_irrl_adjudication_receipt_is_durable_and_non_promoting(tmp_path):
    store, gateway = make_complete_review(tmp_path)
    event = persist_irrl_adjudication(store, "session-1", gateway, "review-1")
    assert event["event_type"] == "IRRL_ADJUDICATION_RECEIPT_RECORDED"
    assert event["payload"]["governance_decision"] == "ACCEPTED_AS_REVIEW"
    assert event["payload"]["claim_state_transition"] == "NONE"
    assert event["payload"]["evidence_promotion"] == "NOT_AUTHORIZED"
    assert event["payload"]["scientific_truth_established"] is False
    assert store.verify("session-1")["valid"] is True


def test_irrl_adjudication_receipt_is_idempotent(tmp_path):
    store, gateway = make_complete_review(tmp_path)
    first = persist_irrl_adjudication(store, "session-1", gateway, "review-1")
    second = persist_irrl_adjudication(store, "session-1", gateway, "review-1")
    assert first == second
    assert len([e for e in store.read_events("session-1")
                if e["event_type"] == "IRRL_ADJUDICATION_RECEIPT_RECORDED"]) == 1


def test_irrl_adjudication_receipt_rejects_incomplete_audit(tmp_path):
    store, gateway = make_complete_review(
        tmp_path, audit_outcome="INCOMPLETE", governance=False
    )
    with pytest.raises(AdjudicationReceiptError, match="COMPLETE"):
        persist_irrl_adjudication(store, "session-1", gateway, "review-1")
    assert not any(e["event_type"] == "IRRL_ADJUDICATION_RECEIPT_RECORDED"
                   for e in store.read_events("session-1"))


def test_irrl_adjudication_receipt_requires_governance_decision(tmp_path):
    store, gateway = make_complete_review(tmp_path, governance=False)
    with pytest.raises(AdjudicationReceiptError, match="governance decision"):
        persist_irrl_adjudication(store, "session-1", gateway, "review-1")
    assert not any(e["event_type"] == "IRRL_ADJUDICATION_RECEIPT_RECORDED"
                   for e in store.read_events("session-1"))
