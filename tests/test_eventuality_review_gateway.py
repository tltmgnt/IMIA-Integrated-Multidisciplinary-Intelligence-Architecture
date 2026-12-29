from datetime import datetime, timezone
import hashlib

import pytest

from imia.campaign_evidence_registry import CampaignEvidenceRegistry
from imia.evidence import EvidenceRecord
from imia.eventuality_ingest import persist_assessment, request_evidence_review
from imia.independent_review_gateway import IndependentReviewGateway, ReviewGatewayError
from imia.proof_registry import Claim, ProofRegistry
from imia.research_event_store import ResearchEventStore


SOURCE_BYTES = b"p cnf 2 1\\n1 -2 0\\n"


def assessment_report():
    return {
        "schema": "imia-cnf-eventuality-assessment-v1",
        "status": "ASSESSED",
        "input_sha256": hashlib.sha256(SOURCE_BYTES).hexdigest(),
        "canonical_sha256": "b" * 64,
        "events": [{"event_id": "E001", "evidence": ["variables=2", "clauses=1"]}],
        "parse_error": None,
        "candidate_only": True,
        "evidence_promotion": "NOT_AUTHORIZED",
    }


def make_registry():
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
        description="Synthetic test artifact; not proof of a mathematical claim",
    ))
    return registry


def make_request(tmp_path):
    store = ResearchEventStore(tmp_path / "research-events.sqlite")
    assessment = persist_assessment(store, "session-1", assessment_report(), source_bytes=SOURCE_BYTES)
    registry = make_registry()
    request = request_evidence_review(
        store, "session-1", assessment["payload"]["assessment_id"],
        registry, "claim-1", ["ev-1"], requested_by="researcher-1",
        rationale="Request independent review of the registered artifact.",
    )
    gateway = IndependentReviewGateway(
        tmp_path / "irrl.sqlite", registry.proof_registry, registry
    )
    return store, registry, request, gateway


def test_review_request_becomes_digest_pinned_irrl_invitation(tmp_path):
    store, registry, request, gateway = make_request(tmp_path)
    before = registry.proof_registry.to_dict()
    invitation = gateway.create_invitation_from_evidence_review_request(
        research_event_store=store, session_id="session-1",
        review_request_id=request["payload"]["review_request_id"],
        invitation_id="invite-1", campaign_id="p-vs-np",
        authors=("author-1",), scope=("sat_witness_review",),
    )
    assert invitation["claim_id"] == "claim-1"
    assert invitation["evidence_ids"] == ["ev-1"]
    assert invitation["dossier_revision"] == 1
    assert invitation["dossier_digest"] == request["event_digest"]
    assert invitation["source_review_request_id"] == request["payload"]["review_request_id"]
    assert registry.proof_registry.to_dict() == before
    assert gateway.verify_event_chain()["valid"] is True


def test_review_request_cannot_create_two_irrl_invitations(tmp_path):
    store, _, request, gateway = make_request(tmp_path)
    kwargs = dict(
        research_event_store=store, session_id="session-1",
        review_request_id=request["payload"]["review_request_id"],
        campaign_id="p-vs-np", authors=("author-1",), scope=("sat_witness_review",),
    )
    gateway.create_invitation_from_evidence_review_request(
        **kwargs, invitation_id="invite-1"
    )
    with pytest.raises(ReviewGatewayError, match="source review request already used"):
        gateway.create_invitation_from_evidence_review_request(
            **kwargs, invitation_id="invite-2"
        )
    with gateway._connect() as db:
        assert db.execute("SELECT COUNT(*) FROM irrl_invitations").fetchone()[0] == 1
    assert gateway.verify_event_chain()["valid"] is True


def test_stale_registry_state_blocks_invitation_without_write(tmp_path):
    store, registry, request, gateway = make_request(tmp_path)
    registry.register_evidence(EvidenceRecord(
        evidence_id="ev-extra", source_id="extra-source",
        locator="https://example.invalid/extra.json",
        evidence_type="computational-output",
        collected_at=datetime.now(timezone.utc).isoformat(),
        method="separate-ingestion",
        description="Changes the registry snapshot after request creation",
    ))
    with pytest.raises(ReviewGatewayError, match="registry changed"):
        gateway.create_invitation_from_evidence_review_request(
            research_event_store=store, session_id="session-1",
            review_request_id=request["payload"]["review_request_id"],
            invitation_id="invite-1", campaign_id="p-vs-np",
            authors=(), scope=("sat_witness_review",),
        )
    with gateway._connect() as db:
        assert db.execute("SELECT COUNT(*) FROM irrl_invitations").fetchone()[0] == 0


def test_changed_evidence_record_blocks_invitation(tmp_path):
    store, registry, request, gateway = make_request(tmp_path)
    registry.evidence["ev-1"].description = "Changed after request"
    with pytest.raises(ReviewGatewayError, match="registry changed"):
        gateway.create_invitation_from_evidence_review_request(
            research_event_store=store, session_id="session-1",
            review_request_id=request["payload"]["review_request_id"],
            invitation_id="invite-1", campaign_id="p-vs-np",
            authors=(), scope=("sat_witness_review",),
        )
    with gateway._connect() as db:
        assert db.execute("SELECT COUNT(*) FROM irrl_invitations").fetchone()[0] == 0


def test_unknown_or_duplicate_review_request_fails_closed(tmp_path):
    store, _, request, gateway = make_request(tmp_path)
    with pytest.raises(ReviewGatewayError, match="resolve exactly once"):
        gateway.create_invitation_from_evidence_review_request(
            research_event_store=store, session_id="session-1",
            review_request_id="missing", invitation_id="invite-1",
            campaign_id="p-vs-np", authors=(), scope=("sat_witness_review",),
        )
    assert gateway.verify_event_chain()["events_checked"] == 0
