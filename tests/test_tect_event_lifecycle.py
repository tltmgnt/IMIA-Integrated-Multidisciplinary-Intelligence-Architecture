from __future__ import annotations

import copy
import hashlib
import json

import pytest
from dataclasses import replace
from pathlib import Path
from uuid import uuid4

import jsonschema

from imia.approval_registry import ApprovalRegistry, approval_request_digest
from imia.campaign_evidence_registry import (
    CampaignEvidenceRegistry,
    CampaignExecutionRecord,
    ReproductionArtifact,
    canonical_digest,
)
from imia.eventuality_ingest import persist_assessment, request_evidence_review
from imia.evidence import EvidenceRecord
from imia.proof_registry import Claim, ProofRegistry
from imia.research_event_store import ZERO_DIGEST, ResearchEventStore, event_digest
from imia.tect_event_lifecycle import (
    AUTHORIZATION_FAILED_EVENT,
    AUTHORIZATION_INTENT_EVENT,
    EVENT_SCOPE_IDS,
    PROPOSED_EVENT,
    TRANSITION_EVENT,
    propose_durable_claim,
    record_durable_transition,
    recover_pending_tect_transitions,
    replay_tect_controller,
    tect_transition_approval_envelope,
)

SESSION = "session-1"
COMMIT = "a" * 40
KEY = b"module-13-test-signing-key-at-least-32-bytes"
SOURCE_BYTES = b"p cnf 2 1\n1 2 0\n"
INPUT_DIGEST = hashlib.sha256(SOURCE_BYTES).hexdigest()


def make_registry():
    proof = ProofRegistry(claims=[Claim(
        "claim-1",
        "The bounded CNF input satisfies the stated structural condition.",
        "UNDER_REVIEW", evidence_ids=("ev-1",), provenance=("fixture:module-13",),
    )])
    registry = CampaignEvidenceRegistry(proof)
    registry.register_evidence(EvidenceRecord.now(
        evidence_id="ev-1", source_id="module-13-fixture",
        locator="https://example.invalid/module-13/evidence.json",
        evidence_type="computational-output", method="controlled-test-fixture",
        description="Synthetic evidence; not a mathematical proof.",
    ))
    output = {"bounded_fixture": "result-1"}
    digest = canonical_digest(output)
    registry.register_campaign(CampaignExecutionRecord(
        run_id="campaign-run-1", problem_id="p-vs-np", claim_id="claim-1",
        started_at="2026-12-28T11:00:00Z", completed_at="2026-12-28T12:00:00Z",
        method="primary-fixture-execution", implementation_id="primary-implementation",
        operator_id="primary-operator", environment_id="primary-environment",
        configuration={"fixture": True, "input_digest": INPUT_DIGEST},
        output=output, output_digest=digest,
        evidence_ids=("ev-1",),
        reproduction=ReproductionArtifact(
            reproduction_id="repro-1", implementation_id="independent-implementation",
            operator_id="independent-operator", environment_id="independent-environment",
            executed_at="2026-12-28T12:00:00Z", payload=output,
            payload_digest=digest, method="independent-fixture-replay",
            input_digest=INPUT_DIGEST,
        ),
    ))
    return registry


def make_approvals():
    return ApprovalRegistry(
        signing_key=KEY,
        authorize_approver=lambda approver, digest: True,
        clock=lambda: 100.0,
    )


def issue_transition_approval(approvals, registry, claim_id, action, *,
                              actor, rationale, evidence_ids=(),
                              reproduction_record="", review_request_id=None,
                              store=None, expires_at=200.0):
    experiment_id = None
    input_digest = None
    assessment_event_digest = None
    candidate_occurrence_ids = []
    if review_request_id is not None:
        if not isinstance(store, ResearchEventStore):
            raise ValueError("store is required to bind approval to assessment provenance")
        history = store.read_events(SESSION)
        reviews = [
            item for item in history
            if item.get("event_type") == "CNF_EVIDENCE_REVIEW_REQUESTED"
            and item.get("payload", {}).get("review_request_id") == review_request_id
        ]
        if len(reviews) != 1:
            raise ValueError("review request must resolve exactly once")
        review = reviews[0]["payload"]
        experiment_id = review["assessment_id"]
        assessments = [
            item for item in history
            if item.get("event_type") == "CNF_INPUT_ASSESSMENT_RECORDED"
            and item.get("payload", {}).get("assessment_id") == experiment_id
        ]
        if len(assessments) != 1:
            raise ValueError("assessment must resolve exactly once")
        input_digest = assessments[0]["payload"]["input_sha256"]
        assessment_event_digest = assessments[0]["event_digest"]
        candidate_occurrence_ids = review["candidate_occurrence_ids"]
    envelope = tect_transition_approval_envelope(
        SESSION, claim_id, action, requested_by=actor, rationale=rationale,
        evidence_ids=list(evidence_ids), reproduction_record=reproduction_record,
        review_request_id=review_request_id,
        registry_state_digest=canonical_digest(registry.to_dict()),
        commit_sha=COMMIT, experiment_id=experiment_id, input_digest=input_digest,
        assessment_event_digest=assessment_event_digest,
        candidate_occurrence_ids=candidate_occurrence_ids,
    )
    issued = approvals.issue(
        request_digest=approval_request_digest(envelope),
        approver_id=f"authorized:{actor}", reason=f"Authorize {action}",
        issued_at=90.0, expires_at=expires_at,
    )
    return issued["approval_id"]


def approved_transition(store, registry, approvals, claim_id, action, *,
                        actor, rationale, evidence_ids=(),
                        reproduction_record="", review_request_id=None):
    approval_id = issue_transition_approval(
        approvals, registry, claim_id, action, actor=actor, rationale=rationale,
        evidence_ids=evidence_ids, reproduction_record=reproduction_record,
        review_request_id=review_request_id, store=store,
    )
    return record_durable_transition(
        store, SESSION, registry, claim_id, action, actor=actor,
        rationale=rationale, evidence_ids=evidence_ids,
        reproduction_record=reproduction_record, review_request_id=review_request_id,
        commit_sha=COMMIT, approval_registry=approvals,
        approval_id=approval_id,
    )


def make_review(store, registry):
    report = {
        "schema": "imia-cnf-eventuality-assessment-v1", "status": "ASSESSED",
        "input_sha256": INPUT_DIGEST, "canonical_sha256": "b" * 64,
        "events": [{"event_id": "E001", "evidence": ["variables=2", "clauses=1"]}],
        "parse_error": None, "candidate_only": True,
        "evidence_promotion": "NOT_AUTHORIZED",
    }
    assessment = persist_assessment(store, SESSION, report, source_bytes=SOURCE_BYTES)
    return request_evidence_review(
        store, SESSION, assessment["payload"]["assessment_id"], registry,
        "claim-1", ["ev-1"], requested_by="researcher",
        rationale="Submit registered evidence for review.",
    )


def start_reviewed_claim(store, registry, approvals):
    proposal, _ = propose_durable_claim(
        store, SESSION, registry, "claim-1", actor="researcher",
        rationale="Open claim for review.", commit_sha=COMMIT,
        approval_registry=approvals,
    )
    transition, controller = approved_transition(
        store, registry, approvals, "claim-1", "under_review",
        actor="requester", rationale="Begin evidence review.",
    )
    return proposal, transition, controller


def test_durable_approved_transition_replays_from_recovered_approval_registry(tmp_path):
    store = ResearchEventStore(tmp_path / "events.sqlite3")
    registry, approvals = make_registry(), make_approvals()
    review = make_review(store, registry)
    proposal, _, _ = start_reviewed_claim(store, registry, approvals)
    event, controller = approved_transition(
        store, registry, approvals, "claim-1", "supported",
        actor="review-requester", rationale="Evidence reviewed.",
        evidence_ids=["ev-1"], review_request_id=review["payload"]["review_request_id"],
    )
    assert proposal["event_type"] == PROPOSED_EVENT
    assert event["event_type"] == TRANSITION_EVENT
    assert event["payload"]["event_id"] == "UNCLASSIFIED"
    assert event["payload"]["event_scope_id"] == EVENT_SCOPE_IDS[TRANSITION_EVENT]
    assert event["payload"]["investigation_required"] is True
    assert event["payload"]["commit_sha"] == COMMIT
    assert event["payload"]["previous_state"] == "under_review"
    assert event["payload"]["proposed_state"] == "SUPPORTED"
    assert event["payload"]["governance_decision"] == "ACCEPT"
    assert event["payload"]["approval_audit_valid"] is True
    assert event["payload"]["experiment_id"] == review["payload"]["assessment_id"]
    assert event["payload"]["input_digest"] == INPUT_DIGEST
    assert event["payload"]["assessment_event_digest"] == review["payload"]["assessment_event_digest"]
    assert event["payload"]["candidate_occurrence_ids"] == review["payload"]["candidate_occurrence_ids"]
    assert event["payload"]["approval_request"]["assessment_event_digest"] == (
        review["payload"]["assessment_event_digest"]
    )
    assert event["payload"]["approval_request"]["input_digest"] == INPUT_DIGEST
    intent = next(
        item for item in store.read_events(SESSION)
        if item["event_type"] == "TECT_X_TRANSITION_AUTHORIZATION_REQUESTED"
        and item["payload"]["approval_id"] == event["payload"]["approval_id"]
    )
    assert event["payload"]["supersedes"] == intent["payload"]["record_id"]
    assert event["payload"]["evidence_promotion"] == "NOT_AUTHORIZED"
    assert event["payload"]["scientific_truth_established"] is False
    schema_path = (
        Path(__file__).resolve().parents[1]
        / "research/p-vs-np/eventuality/EVENT_SCHEMA.json"
    )
    event_schema = json.loads(schema_path.read_text(encoding="utf-8"))
    for stored_event in store.read_events(SESSION):
        event_record = stored_event.get("payload", {}).get("event_record")
        if event_record is not None:
            jsonschema.validate(
                event_record, event_schema,
                format_checker=jsonschema.FormatChecker(),
            )
    assert controller.claim("claim-1")["status"] == "supported"

    restored = ApprovalRegistry.from_recovery_snapshot(
        approvals.recovery_snapshot(), signing_key=KEY,
        authorize_approver=lambda approver, digest: True, clock=lambda: 100.0,
    )
    reopened = ResearchEventStore(tmp_path / "events.sqlite3")
    replayed = replay_tect_controller(reopened, SESSION, registry, restored)
    assert replayed.history() == controller.history()
    assert replayed.claim("claim-1") == controller.claim("claim-1")
    assert registry.proof_registry.claims[0].status == "UNDER_REVIEW"
    assert reopened.verify(SESSION)["valid"] is True


def test_transition_without_approval_fails_closed(tmp_path):
    store = ResearchEventStore(tmp_path / "events.sqlite3")
    registry, approvals = make_registry(), make_approvals()
    review = make_review(store, registry)
    start_reviewed_claim(store, registry, approvals)
    before = store.read_events(SESSION)
    try:
        record_durable_transition(
            store, SESSION, registry, "claim-1", "supported",
            actor="requester", rationale="No approval supplied.",
            evidence_ids=["ev-1"], review_request_id=review["payload"]["review_request_id"],
            commit_sha=COMMIT, approval_registry=approvals,
        )
    except PermissionError as exc:
        assert "one-time approval_id" in str(exc)
    else:
        raise AssertionError("unauthorized transition accepted")
    after = store.read_events(SESSION)
    assert after[:-1] == before
    assert after[-1]["event_type"] == "TECT_X_TRANSITION_REJECTED"
    assert after[-1]["payload"]["governance_decision"] == "DEFER"


def test_review_request_and_evidence_must_match_before_approval_consumption(tmp_path):
    store = ResearchEventStore(tmp_path / "events.sqlite3")
    registry, approvals = make_registry(), make_approvals()
    review = make_review(store, registry)
    start_reviewed_claim(store, registry, approvals)
    before = store.read_events(SESSION)
    for ids, review_id in ((["missing"], review["payload"]["review_request_id"]),
                           ([], review["payload"]["review_request_id"]),
                           (["ev-1"], None)):
        try:
            approved_transition(
                store, registry, approvals, "claim-1", "supported",
                actor="requester", rationale="Invalid evidence/review binding.",
                evidence_ids=ids, review_request_id=review_id,
            )
        except (KeyError, ValueError):
            pass
        else:
            raise AssertionError("invalid evidence/review binding accepted")
    after = store.read_events(SESSION)
    assert after[:-3] == before
    assert all(
        event["event_type"] == "TECT_X_TRANSITION_REJECTED"
        for event in after[-3:]
    )


def test_review_request_for_another_claim_is_rejected(tmp_path):
    store = ResearchEventStore(tmp_path / "events.sqlite3")
    registry, approvals = make_registry(), make_approvals()
    review = make_review(store, registry)
    start_reviewed_claim(store, registry, approvals)
    other = CampaignEvidenceRegistry(ProofRegistry(claims=[
        Claim("other", "Other claim", "UNDER_REVIEW", evidence_ids=("ev-1",))
    ]))
    other.register_evidence(registry.resolve_evidence("ev-1"))
    assessment = persist_assessment(store, SESSION, {
        "schema": "imia-cnf-eventuality-assessment-v1", "status": "ASSESSED",
        "input_sha256": INPUT_DIGEST, "canonical_sha256": "b" * 64,
        "events": [{"event_id": "E001", "evidence": ["fixture"]}],
        "parse_error": None, "candidate_only": True,
        "evidence_promotion": "NOT_AUTHORIZED",
    }, source_bytes=SOURCE_BYTES)
    other_review = request_evidence_review(
        store, SESSION, assessment["payload"]["assessment_id"], other,
        "other", ["ev-1"], requested_by="researcher", rationale="Other claim review.",
    )
    before = store.read_events(SESSION)
    try:
        approved_transition(
            store, registry, approvals, "claim-1", "supported",
            actor="requester", rationale="Wrong claim review.",
            evidence_ids=["ev-1"],
            review_request_id=other_review["payload"]["review_request_id"],
        )
    except ValueError as exc:
        assert "claim does not match" in str(exc)
    else:
        raise AssertionError("mismatched review request accepted")
    after = store.read_events(SESSION)
    assert after[:-1] == before
    assert after[-1]["event_type"] == "TECT_X_TRANSITION_REJECTED"
    assert review["payload"]["claim_id"] == "claim-1"


def test_reproduced_requires_campaign_registry_independent_record(tmp_path):
    store = ResearchEventStore(tmp_path / "events.sqlite3")
    registry, approvals = make_registry(), make_approvals()
    review = make_review(store, registry)
    start_reviewed_claim(store, registry, approvals)
    approved_transition(
        store, registry, approvals, "claim-1", "supported",
        actor="requester", rationale="Evidence reviewed.", evidence_ids=["ev-1"],
        review_request_id=review["payload"]["review_request_id"],
    )
    try:
        approved_transition(
            store, registry, approvals, "claim-1", "reproduced",
            actor="replicator", rationale="No campaign reproduction.",
            evidence_ids=["ev-1"],
            review_request_id=review["payload"]["review_request_id"],
        )
    except ValueError as exc:
        assert "reproduction_record" in str(exc)
    else:
        raise AssertionError("reproduction without registry record accepted")
    event, replayed = approved_transition(
        store, registry, approvals, "claim-1", "reproduced",
        actor="replicator", rationale="Independent campaign reproduction reviewed.",
        evidence_ids=["ev-1"], reproduction_record="campaign-run-1",
        review_request_id=review["payload"]["review_request_id"],
    )
    assert event["payload"]["reproduction_record"] == "campaign-run-1"
    assert replayed.claim("claim-1")["status"] == "reproduced"
    assert replay_tect_controller(store, SESSION, registry, approvals).history() == replayed.history()




def test_reproduced_transition_rejects_campaign_for_different_input_digest(tmp_path):
    store = ResearchEventStore(tmp_path / "events.sqlite3")
    registry, approvals = make_registry(), make_approvals()
    campaign = registry.campaigns["campaign-run-1"]
    registry.campaigns["campaign-run-1"] = replace(
        campaign,
        configuration={"fixture": True, "input_digest": "c" * 64},
        reproduction=replace(campaign.reproduction, input_digest="c" * 64),
    )
    review = make_review(store, registry)
    start_reviewed_claim(store, registry, approvals)
    approved_transition(
        store, registry, approvals, "claim-1", "supported",
        actor="requester", rationale="Evidence reviewed.", evidence_ids=["ev-1"],
        review_request_id=review["payload"]["review_request_id"],
    )
    try:
        approved_transition(
            store, registry, approvals, "claim-1", "reproduced",
            actor="replicator", rationale="Campaign is for a different input.",
            evidence_ids=["ev-1"], reproduction_record="campaign-run-1",
            review_request_id=review["payload"]["review_request_id"],
        )
    except ValueError as exc:
        assert "input digest" in str(exc)
    else:
        raise AssertionError("reproduction for a different input digest was accepted")
    history = store.read_events(SESSION)
    assert history[-1]["event_type"] == "TECT_X_TRANSITION_REJECTED"
    assert replay_tect_controller(store, SESSION, registry, approvals).claim(
        "claim-1"
    )["status"] == "supported"


def test_invalid_transition_and_replay_tampering_fail_closed(tmp_path):
    store = ResearchEventStore(tmp_path / "events.sqlite3")
    registry, approvals = make_registry(), make_approvals()
    propose_durable_claim(
        store, SESSION, registry, "claim-1", actor="researcher",
        rationale="Initial proposal.", commit_sha=COMMIT, approval_registry=approvals,
    )
    before = store.read_events(SESSION)
    try:
        propose_durable_claim(
            store, SESSION, registry, "missing-claim", actor="researcher",
            rationale="Proposal references an unknown claim.", commit_sha=COMMIT,
            approval_registry=approvals,
        )
    except KeyError:
        pass
    else:
        raise AssertionError("proposal for unknown claim accepted")
    after_proposal_rejection = store.read_events(SESSION)
    assert after_proposal_rejection[:-1] == before
    assert after_proposal_rejection[-1]["event_type"] == (
        "TECT_X_CLAIM_PROPOSAL_REJECTED"
    )

    try:
        approved_transition(
            store, registry, approvals, "claim-1", "not-a-state",
            actor="requester", rationale="Invalid transition.",
        )
    except ValueError:
        pass
    else:
        raise AssertionError("invalid state transition accepted")
    after = store.read_events(SESSION)
    assert after[:-1] == after_proposal_rejection
    assert after[-1]["event_type"] == "TECT_X_TRANSITION_REJECTED"

    event = {
        "sequence": len(after), "event_type": TRANSITION_EVENT,
        "payload": {
            "claim_id": "claim-1", "action": "supported", "actor": "reviewer",
            "rationale": "Bypass approval.", "evidence_ids": ["ev-1"],
            "evidence_digests": [], "reproduction_record": "",
            "governance": "AUTHORIZED_APPROVAL_CONSUMED",
            "evidence_promotion": "NOT_AUTHORIZED",
            "scientific_truth_established": False,
            "occurred_at": "2026-12-28T00:00:00Z",
        },
        "previous_digest": after[-1]["event_digest"],
    }
    event["event_digest"] = event_digest(event)
    store.append_event(SESSION, event)
    try:
        replay_tect_controller(store, SESSION, registry, approvals)
    except ValueError:
        pass
    else:
        raise AssertionError("transition without valid approval replayed")


def test_governed_replay_detects_registry_and_approval_missing_or_drift(tmp_path):
    store = ResearchEventStore(tmp_path / "events.sqlite3")
    registry, approvals = make_registry(), make_approvals()
    review = make_review(store, registry)
    start_reviewed_claim(store, registry, approvals)
    approved_transition(
        store, registry, approvals, "claim-1", "supported",
        actor="requester", rationale="Evidence reviewed.", evidence_ids=["ev-1"],
        review_request_id=review["payload"]["review_request_id"],
    )
    for current_registry, current_approvals in ((None, approvals), (registry, None)):
        try:
            replay_tect_controller(store, SESSION, current_registry, current_approvals)
        except ValueError:
            pass
        else:
            raise AssertionError("governed replay accepted without required authorities")

    registry.evidence["ev-1"] = EvidenceRecord.now(
        evidence_id="ev-1", source_id="module-13-fixture",
        locator="https://example.invalid/module-13/evidence.json",
        evidence_type="computational-output", method="controlled-test-fixture",
        description="Changed evidence record.",
    )
    try:
        replay_tect_controller(store, SESSION, registry, approvals)
    except ValueError as exc:
        assert "snapshot changed" in str(exc) or "evidence changed" in str(exc)
    else:
        raise AssertionError("replay accepted changed evidence registry")
    assert store.verify(SESSION)["valid"] is True


def test_concurrent_append_invalidates_stale_tect_preflight(tmp_path, monkeypatch):
    from imia.research_event_store import ResearchEventIntegrityError

    store = ResearchEventStore(tmp_path / "events.sqlite3")
    registry = make_registry()
    original_append = store.append_event
    injected = False

    def append_with_interleaving(session_id, event):
        nonlocal injected
        if not injected:
            injected = True
            concurrent = {
                "sequence": 0, "event_type": "CONCURRENT_NON_TECT_EVENT",
                "payload": {"source": "race-injection"}, "previous_digest": "0" * 64,
            }
            concurrent["event_digest"] = event_digest(concurrent)
            original_append(session_id, concurrent)
        return original_append(session_id, event)

    monkeypatch.setattr(store, "append_event", append_with_interleaving)
    try:
        propose_durable_claim(
            store, SESSION, registry, "claim-1", actor="researcher",
            rationale="Proposal raced with another writer.", commit_sha=COMMIT,
        )
    except ResearchEventIntegrityError:
        pass
    else:
        raise AssertionError("stale TECT preflight appended after concurrent write")
    history = store.read_events(SESSION)
    assert len(history) == 2
    assert history[0]["event_type"] == "CONCURRENT_NON_TECT_EVENT"
    assert history[1]["event_type"] == "TECT_X_CLAIM_PROPOSAL_REJECTED"
    assert replay_tect_controller(store, SESSION).history() == ()


def test_revoked_approval_cannot_authorize_transition(tmp_path):
    store = ResearchEventStore(tmp_path / "events.sqlite3")
    registry, approvals = make_registry(), make_approvals()
    review = make_review(store, registry)
    start_reviewed_claim(store, registry, approvals)
    rationale = "Attempt with revoked approval."
    approval_id = issue_transition_approval(
        approvals, registry, "claim-1", "supported",
        actor="requester", rationale=rationale, evidence_ids=["ev-1"],
        review_request_id=review["payload"]["review_request_id"],
        store=store,
    )
    approvals.revoke(
        approval_id, revoked_by="authorized:security-reviewer",
        reason="Approval withdrawn before consumption.",
    )
    try:
        record_durable_transition(
            store, SESSION, registry, "claim-1", "supported",
            actor="requester", rationale=rationale, evidence_ids=["ev-1"],
            review_request_id=review["payload"]["review_request_id"],
            commit_sha=COMMIT, approval_registry=approvals, approval_id=approval_id,
        )
    except PermissionError:
        pass
    else:
        raise AssertionError("revoked approval authorized a TECT transition")
    assert approvals.record_snapshot(approval_id)["status"] == "REVOKED"
    history = store.read_events(SESSION)
    assert history[-1]["event_type"] == "TECT_X_TRANSITION_REJECTED"
    assert replay_tect_controller(store, SESSION, registry, approvals).claim(
        "claim-1"
    )["status"] == "under_review"


def test_terminal_append_failure_keeps_intent_and_consumed_approval_blocked(tmp_path, monkeypatch):
    from imia.research_event_store import ResearchEventIntegrityError

    store = ResearchEventStore(tmp_path / "events.sqlite3")
    registry, approvals = make_registry(), make_approvals()
    review = make_review(store, registry)
    start_reviewed_claim(store, registry, approvals)
    rationale = "Simulate failure after durable authorization intent."
    approval_id = issue_transition_approval(
        approvals, registry, "claim-1", "supported",
        actor="requester", rationale=rationale, evidence_ids=["ev-1"],
        review_request_id=review["payload"]["review_request_id"],
        store=store,
    )
    before = store.read_events(SESSION)
    original_append_events = store.append_events

    def fail_terminal_append(session_id, events):
        if any(item.get("event_type") == TRANSITION_EVENT for item in events):
            raise ResearchEventIntegrityError("injected terminal append failure")
        return original_append_events(session_id, events)

    monkeypatch.setattr(store, "append_events", fail_terminal_append)
    with pytest.raises(ResearchEventIntegrityError, match="terminal append failure"):
        record_durable_transition(
            store, SESSION, registry, "claim-1", "supported",
            actor="requester", rationale=rationale, evidence_ids=["ev-1"],
            review_request_id=review["payload"]["review_request_id"],
            commit_sha=COMMIT, approval_registry=approvals, approval_id=approval_id,
        )

    after = store.read_events(SESSION)
    assert after[:len(before)] == before
    assert after[-1]["event_type"] == "TECT_X_TRANSITION_REJECTED"
    assert approvals.record_snapshot(approval_id)["status"] == "CONSUMED"
    intents = [
        item for item in after
        if item["event_type"] == AUTHORIZATION_INTENT_EVENT
        and item["payload"].get("approval_id") == approval_id
    ]
    transitions = [
        item for item in after
        if item["event_type"] == TRANSITION_EVENT
        and item["payload"].get("approval_id") == approval_id
    ]
    assert len(intents) == 1
    assert transitions == []
    with pytest.raises(PermissionError, match="ambiguous approval-consumption outcome"):
        recover_pending_tect_transitions(
            store, SESSION, registry, signing_key=KEY,
            authorize_approver=lambda *_: True, clock=lambda: 101.0,
        )
    with pytest.raises(PermissionError, match="terminal approval without a committed transition"):
        replay_tect_controller(store, SESSION, registry, approvals)
    assert registry.proof_registry.claims[0].status == "UNDER_REVIEW"


def test_preconsumption_interruption_leaves_durable_intent_and_blocks_retry(
    tmp_path, monkeypatch
):
    store = ResearchEventStore(tmp_path / "events.sqlite3")
    registry, approvals = make_registry(), make_approvals()
    review = make_review(store, registry)
    start_reviewed_claim(store, registry, approvals)
    rationale = "Interruption before one-time approval consumption."
    approval_id = issue_transition_approval(
        approvals, registry, "claim-1", "supported",
        actor="requester", rationale=rationale, evidence_ids=["ev-1"],
        review_request_id=review["payload"]["review_request_id"],
        store=store,
    )
    original_consume = approvals.consume

    def interrupted_consume(*args, **kwargs):
        raise RuntimeError("injected interruption before approval consumption")

    monkeypatch.setattr(approvals, "consume", interrupted_consume)
    with pytest.raises(RuntimeError, match="injected interruption"):
        record_durable_transition(
            store, SESSION, registry, "claim-1", "supported",
            actor="requester", rationale=rationale, evidence_ids=["ev-1"],
            review_request_id=review["payload"]["review_request_id"],
            commit_sha=COMMIT, approval_registry=approvals, approval_id=approval_id,
        )

    assert approvals.record_snapshot(approval_id)["status"] == "ISSUED"
    history = store.read_events(SESSION)
    intents = [
        item for item in history
        if item["event_type"] == AUTHORIZATION_INTENT_EVENT
        and item["payload"].get("approval_id") == approval_id
    ]
    transitions = [
        item for item in history
        if item["event_type"] == TRANSITION_EVENT
        and item["payload"].get("approval_id") == approval_id
    ]
    assert len(intents) == 1
    assert transitions == []
    with pytest.raises(PermissionError, match="ambiguous approval-consumption outcome"):
        recover_pending_tect_transitions(
            store, SESSION, registry, signing_key=KEY,
            authorize_approver=lambda *_: True, clock=lambda: 100.0,
        )
    # Conservative recovery requires a new approval; it does not silently
    # retry even though this injected failure happened before consume.
    assert approvals.record_snapshot(approval_id)["status"] == "ISSUED"


def test_scoped_event_catalog_matches_executable_event_ids():
    root = Path(__file__).resolve().parents[1]
    catalog_path = (
        root / "research/p-vs-np/eventuality/MODULE_13_EVENT_CATALOG.json"
    )
    catalog = json.loads(catalog_path.read_text(encoding="utf-8"))
    schema_path = catalog_path.with_name("MODULE_13_EVENT_CATALOG.schema.json")
    jsonschema.validate(
        catalog, json.loads(schema_path.read_text(encoding="utf-8"))
    )
    actual = {
        item["event_type"]: item["local_event_id"]
        for item in catalog["events"]
    }
    assert actual == EVENT_SCOPE_IDS
    assert len(actual) == len(catalog["events"])
    assert catalog["canonical_catalog"].endswith("EVENTUALITY_CATALOG.json")


def test_proposal_requires_exact_commit_sha_and_records_rejection(tmp_path):
    store = ResearchEventStore(tmp_path / "events.sqlite3")
    registry = make_registry()
    try:
        propose_durable_claim(
            store, SESSION, registry, "claim-1",
            actor="researcher", rationale="Proposal without source commit.",
        )
    except ValueError as exc:
        assert "exact commit_sha" in str(exc)
    else:
        raise AssertionError("proposal without exact commit SHA was accepted")
    history = store.read_events(SESSION)
    assert history[-1]["event_type"] == "TECT_X_CLAIM_PROPOSAL_REJECTED"
    assert history[-1]["payload"]["event_record"]["commit_sha"] is None
    assert not any(event["event_type"] == PROPOSED_EVENT for event in history)


def test_expired_approval_is_durably_failed_and_not_replayed(tmp_path):
    store = ResearchEventStore(tmp_path / "events.sqlite3")
    registry, approvals = make_registry(), make_approvals()
    review = make_review(store, registry)
    start_reviewed_claim(store, registry, approvals)
    rationale = "Expired approval must become a durable negative result."
    approval_id = issue_transition_approval(
        approvals, registry, "claim-1", "supported",
        actor="requester", rationale=rationale, evidence_ids=["ev-1"],
        review_request_id=review["payload"]["review_request_id"],
        expires_at=95.0,
        store=store,
    )
    try:
        record_durable_transition(
            store, SESSION, registry, "claim-1", "supported",
            actor="requester", rationale=rationale, evidence_ids=["ev-1"],
            review_request_id=review["payload"]["review_request_id"],
            commit_sha=COMMIT, approval_registry=approvals, approval_id=approval_id,
        )
    except PermissionError as exc:
        assert "APPROVAL_EXPIRED" in str(exc)
    else:
        raise AssertionError("expired approval authorized a TECT transition")

    history = store.read_events(SESSION)
    failures = [
        event for event in history
        if event["event_type"] == "TECT_X_TRANSITION_AUTHORIZATION_FAILED"
    ]
    assert len(failures) == 1
    assert failures[0]["payload"]["decision"] == "APPROVAL_EXPIRED"
    assert approvals.record_snapshot(approval_id)["status"] == "EXPIRED"
    assert not any(
        event["event_type"] == TRANSITION_EVENT
        and event["payload"].get("approval_id") == approval_id
        for event in history
    )
    assert replay_tect_controller(store, SESSION, registry, approvals).claim(
        "claim-1"
    )["status"] == "under_review"
    assert recover_pending_tect_transitions(
        store, SESSION, registry, signing_key=KEY,
        authorize_approver=lambda approver, digest: True,
        clock=lambda: 100.0,
    ) == []


def test_tampered_approval_audit_chain_blocks_before_intent(tmp_path):
    store = ResearchEventStore(tmp_path / "events.sqlite3")
    registry, approvals = make_registry(), make_approvals()
    propose_durable_claim(
        store, SESSION, registry, "claim-1",
        actor="researcher", rationale="Open claim for audit-chain test.",
        commit_sha=COMMIT,
    )
    rationale = "Reject corrupted approval audit chain."
    approval_id = issue_transition_approval(
        approvals, registry, "claim-1", "under_review",
        actor="requester", rationale=rationale, store=store,
    )
    approvals.events[0]["event_digest"] = "0" * 64
    assert approvals.audit_is_valid() is False
    try:
        record_durable_transition(
            store, SESSION, registry, "claim-1", "under_review",
            actor="requester", rationale=rationale,
            commit_sha=COMMIT, approval_registry=approvals, approval_id=approval_id,
        )
    except PermissionError as exc:
        assert "audit chain failed" in str(exc)
    else:
        raise AssertionError("tampered ApprovalRegistry authorized a transition")
    history = store.read_events(SESSION)
    assert not any(
        event["event_type"] == "TECT_X_TRANSITION_AUTHORIZATION_REQUESTED"
        and event["payload"]["approval_id"] == approval_id
        for event in history
    )
    assert history[-1]["event_type"] == "TECT_X_TRANSITION_REJECTED"

def test_reproduced_transition_requires_independent_reproduction_input_digest(tmp_path):
    store = ResearchEventStore(tmp_path / "events.sqlite3")
    registry, approvals = make_registry(), make_approvals()
    campaign = registry.campaigns["campaign-run-1"]
    registry.campaigns["campaign-run-1"] = replace(
        campaign,
        reproduction=replace(campaign.reproduction, input_digest=None),
    )
    review = make_review(store, registry)
    start_reviewed_claim(store, registry, approvals)
    approved_transition(
        store, registry, approvals, "claim-1", "supported",
        actor="requester", rationale="Evidence reviewed.", evidence_ids=["ev-1"],
        review_request_id=review["payload"]["review_request_id"],
    )
    try:
        approved_transition(
            store, registry, approvals, "claim-1", "reproduced",
            actor="replicator", rationale="Reproduction omits input digest.",
            evidence_ids=["ev-1"], reproduction_record="campaign-run-1",
            review_request_id=review["payload"]["review_request_id"],
        )
    except ValueError as exc:
        assert "exact input digest" in str(exc)
    else:
        raise AssertionError("independent reproduction without input digest was accepted")
    assert store.read_events(SESSION)[-1]["event_type"] == "TECT_X_TRANSITION_REJECTED"


def test_orphan_authorization_failure_event_is_rejected(tmp_path):
    store = ResearchEventStore(tmp_path / "orphan-failure.sqlite3")
    registry, approvals = make_registry(), make_approvals()
    approval_id = issue_transition_approval(
        approvals, registry, "claim-1", "under_review",
        actor="requester", rationale="Construct orphan failure record.",
    )
    snapshot = approvals.recovery_snapshot()
    payload = {
        "approval_id": approval_id,
        "approval_request_digest": approvals.record_snapshot(approval_id)["request_digest"],
        "claim_id": "claim-1",
        "experiment_id": None,
        "input_digest": None,
        "assessment_event_digest": None,
        "candidate_occurrence_ids": [],
        "commit_sha": COMMIT,
        "supersedes": None,
        "approval_registry_recovery_snapshot": snapshot,
        "approval_registry_snapshot_digest": canonical_digest(snapshot),
    }
    event = {
        "sequence": 0,
        "event_type": AUTHORIZATION_FAILED_EVENT,
        "payload": payload,
        "previous_digest": ZERO_DIGEST,
    }
    event["event_digest"] = event_digest(event)
    store.append_event(SESSION, event)
    try:
        replay_tect_controller(store, SESSION, registry, approvals)
    except ValueError as exc:
        assert "matching durable intent" in str(exc)
    else:
        raise AssertionError("orphan authorization failure event was replayed")


def test_duplicate_authorization_intent_is_rejected_on_replay(tmp_path):
    store = ResearchEventStore(tmp_path / "source.sqlite3")
    registry, approvals = make_registry(), make_approvals()
    review = make_review(store, registry)
    start_reviewed_claim(store, registry, approvals)
    approved_transition(
        store, registry, approvals, "claim-1", "supported",
        actor="requester", rationale="Create a valid transition for duplication test.",
        evidence_ids=["ev-1"], review_request_id=review["payload"]["review_request_id"],
    )
    history = store.read_events(SESSION)
    target = next(
        event for event in history
        if event["event_type"] == AUTHORIZATION_INTENT_EVENT
        and event["payload"].get("action") == "supported"
    )
    forged = ResearchEventStore(tmp_path / "duplicate-intent.sqlite3")

    def append_rechained(event_type, payload):
        current = forged.read_events(SESSION)
        item = {
            "sequence": len(current),
            "event_type": event_type,
            "payload": payload,
            "previous_digest": current[-1]["event_digest"] if current else ZERO_DIGEST,
        }
        item["event_digest"] = event_digest(item)
        forged.append_event(SESSION, item)

    for event in history:
        append_rechained(event["event_type"], copy.deepcopy(event["payload"]))
        if event is target:
            duplicate = copy.deepcopy(event["payload"])
            duplicate["record_id"] = str(uuid4())
            duplicate["event_record"]["record_id"] = duplicate["record_id"]
            append_rechained(AUTHORIZATION_INTENT_EVENT, duplicate)

    try:
        replay_tect_controller(forged, SESSION, registry, approvals)
    except ValueError as exc:
        assert "exactly one prior authorization intent" in str(exc)
    else:
        raise AssertionError("duplicate authorization intent was replayed")


def test_fi014_intent_is_durable_before_consumption_and_crash_blocks_retry(tmp_path):
    store = ResearchEventStore(tmp_path / "events.sqlite3")
    registry, approvals = make_registry(), make_approvals()
    review = make_review(store, registry)
    start_reviewed_claim(store, registry, approvals)
    rationale = "Exercise crash after one-time approval consumption."
    approval_id = issue_transition_approval(
        approvals, registry, "claim-1", "supported",
        actor="review-requester", rationale=rationale,
        evidence_ids=["ev-1"],
        review_request_id=review["payload"]["review_request_id"],
        store=store,
    )

    original_consume = approvals.consume

    def consume_then_interrupt(*args, **kwargs):
        durable_intents = [
            event for event in store.read_events(SESSION)
            if event["event_type"] == AUTHORIZATION_INTENT_EVENT
            and event["payload"].get("approval_id") == approval_id
        ]
        assert len(durable_intents) == 1
        original_consume(*args, **kwargs)
        raise SystemExit("simulated process termination after durable consume")

    approvals.consume = consume_then_interrupt
    with pytest.raises(SystemExit, match="simulated process termination"):
        record_durable_transition(
            store, SESSION, registry, "claim-1", "supported",
            actor="review-requester", rationale=rationale,
            evidence_ids=["ev-1"],
            review_request_id=review["payload"]["review_request_id"],
            commit_sha=COMMIT, approval_registry=approvals,
            approval_id=approval_id,
        )

    history = store.read_events(SESSION)
    intents = [
        event for event in history
        if event["event_type"] == AUTHORIZATION_INTENT_EVENT
        and event["payload"]["approval_id"] == approval_id
    ]
    transitions = [
        event for event in history
        if event["event_type"] == TRANSITION_EVENT
        and event["payload"]["approval_id"] == approval_id
    ]
    assert len(intents) == 1
    assert transitions == []
    assert history.index(intents[0]) < len(history)
    assert approvals.record_snapshot(approval_id)["status"] == "CONSUMED"

    # The persisted intent is the crash-recovery marker. Recovery must not
    # infer completion or retry the consumed approval.
    with pytest.raises(PermissionError, match="ambiguous approval-consumption outcome"):
        recover_pending_tect_transitions(
            store, SESSION, registry, signing_key=KEY,
            authorize_approver=lambda *_: True, clock=lambda: 101.0,
        )
    with pytest.raises(PermissionError, match="terminal approval without a committed transition"):
        replay_tect_controller(store, SESSION, registry, approvals)
    assert registry.proof_registry.claims[0].status == "UNDER_REVIEW"
    assert store.verify(SESSION)["valid"] is True
