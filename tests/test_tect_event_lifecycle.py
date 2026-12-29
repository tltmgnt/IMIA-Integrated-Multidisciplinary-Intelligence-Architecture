from __future__ import annotations

from imia.campaign_evidence_registry import (
    CampaignEvidenceRegistry,
    CampaignExecutionRecord,
    ReproductionArtifact,
    canonical_digest,
)
from imia.eventuality_ingest import persist_assessment, request_evidence_review
from imia.evidence import EvidenceRecord
from imia.proof_registry import Claim, ProofRegistry
from imia.research_event_store import ResearchEventStore
from imia.tect_event_lifecycle import (
    PROPOSED_EVENT,
    TRANSITION_EVENT,
    propose_durable_claim,
    record_durable_transition,
    replay_tect_controller,
)


def assessment_report():
    return {
        "schema": "imia-cnf-eventuality-assessment-v1",
        "status": "ASSESSED",
        "input_sha256": "a" * 64,
        "canonical_sha256": "b" * 64,
        "events": [{"event_id": "E001", "evidence": ["variables=2", "clauses=1"]}],
        "parse_error": None,
        "candidate_only": True,
        "evidence_promotion": "NOT_AUTHORIZED",
    }


def make_registry():
    proof = ProofRegistry(claims=[
        Claim(
            "claim-1",
            "The bounded CNF input satisfies the stated structural condition.",
            "UNDER_REVIEW",
            evidence_ids=("ev-1",),
            provenance=("fixture:module-13",),
        )
    ])
    registry = CampaignEvidenceRegistry(proof)
    registry.register_evidence(EvidenceRecord.now(
        evidence_id="ev-1",
        source_id="module-13-fixture",
        locator="https://example.invalid/module-13/evidence.json",
        evidence_type="computational-output",
        method="controlled-test-fixture",
        description="Synthetic evidence record; not a proof of a mathematical claim.",
    ))
    output = {"bounded_fixture": "result-1"}
    output_digest = canonical_digest(output)
    reproduction = ReproductionArtifact(
        reproduction_id="repro-1",
        implementation_id="independent-implementation",
        operator_id="independent-operator",
        environment_id="independent-environment",
        executed_at="2026-12-28T12:00:00Z",
        payload=output,
        payload_digest=output_digest,
        method="independent-fixture-replay",
    )
    registry.register_campaign(CampaignExecutionRecord(
        run_id="campaign-run-1",
        problem_id="p-vs-np",
        claim_id="claim-1",
        started_at="2026-12-28T11:00:00Z",
        completed_at="2026-12-28T12:00:00Z",
        method="primary-fixture-execution",
        implementation_id="primary-implementation",
        operator_id="primary-operator",
        environment_id="primary-environment",
        configuration={"fixture": True},
        output=output,
        output_digest=output_digest,
        evidence_ids=("ev-1",),
        reproduction=reproduction,
    ))
    return registry


def make_review(store, registry):
    assessment = persist_assessment(store, "session-1", assessment_report())
    review = request_evidence_review(
        store,
        "session-1",
        assessment["payload"]["assessment_id"],
        registry,
        "claim-1",
        ["ev-1"],
        requested_by="researcher",
        rationale="Submit the registered artifact for human review.",
    )
    return review


def start_reviewed_claim(store, registry):
    proposal, _ = propose_durable_claim(
        store, "session-1", registry, "claim-1",
        actor="researcher", rationale="Open the registered claim for review.",
    )
    transition, controller = record_durable_transition(
        store, "session-1", registry, "claim-1", "under_review",
        actor="reviewer", rationale="Begin evidence review.",
    )
    return proposal, transition, controller


def test_proposal_and_transition_are_durable_and_replayable(tmp_path):
    store = ResearchEventStore(tmp_path / "events.sqlite3")
    registry = make_registry()
    review = make_review(store, registry)
    proposal, _, _ = start_reviewed_claim(store, registry)
    event, controller = record_durable_transition(
        store, "session-1", registry, "claim-1", "supported",
        actor="review-board", rationale="The submitted evidence was reviewed.",
        evidence_ids=["ev-1"],
        review_request_id=review["payload"]["review_request_id"],
    )

    assert proposal["event_type"] == PROPOSED_EVENT
    assert event["event_type"] == TRANSITION_EVENT
    assert event["payload"]["evidence_promotion"] == "NOT_AUTHORIZED"
    assert event["payload"]["scientific_truth_established"] is False
    assert controller.claim("claim-1")["status"] == "supported"

    reopened = ResearchEventStore(tmp_path / "events.sqlite3")
    replayed = replay_tect_controller(reopened, "session-1", registry)
    assert replayed.history() == controller.history()
    assert replayed.claim("claim-1") == controller.claim("claim-1")
    # TECT lifecycle decisions do not silently mutate the separate proof registry.
    assert registry.proof_registry.claims[0].status == "UNDER_REVIEW"
    assert reopened.verify("session-1")["valid"] is True


def test_supported_transition_requires_persisted_matching_review(tmp_path):
    store = ResearchEventStore(tmp_path / "events.sqlite3")
    registry = make_registry()
    start_reviewed_claim(store, registry)
    before = store.read_events("session-1")

    try:
        record_durable_transition(
            store, "session-1", registry, "claim-1", "supported",
            actor="review-board", rationale="Attempt without review request.",
            evidence_ids=["ev-1"],
        )
    except ValueError as exc:
        assert "review_request_id" in str(exc)
    else:
        raise AssertionError("supported transition without review request was accepted")
    assert store.read_events("session-1") == before


def test_unregistered_or_unlinked_evidence_fails_before_append(tmp_path):
    store = ResearchEventStore(tmp_path / "events.sqlite3")
    registry = make_registry()
    review = make_review(store, registry)
    start_reviewed_claim(store, registry)
    before = store.read_events("session-1")

    for evidence_ids in (["missing"], []):
        try:
            record_durable_transition(
                store, "session-1", registry, "claim-1", "supported",
                actor="review-board", rationale="Attempt invalid evidence mapping.",
                evidence_ids=evidence_ids,
                review_request_id=review["payload"]["review_request_id"],
            )
        except (KeyError, ValueError):
            pass
        else:
            raise AssertionError("invalid evidence mapping was accepted")
    assert store.read_events("session-1") == before


def test_transition_rejects_review_request_for_another_claim(tmp_path):
    store = ResearchEventStore(tmp_path / "events.sqlite3")
    registry = make_registry()
    review = make_review(store, registry)
    start_reviewed_claim(store, registry)
    # Mutating the request's claim would invalidate the store digest; a second
    # valid request for another claim cannot be created without a matching claim.
    other = CampaignEvidenceRegistry(ProofRegistry(claims=[
        Claim("other-claim", "Other claim", "UNDER_REVIEW", evidence_ids=("ev-1",))
    ]))
    other.register_evidence(registry.resolve_evidence("ev-1"))
    assessment = persist_assessment(store, "session-1", assessment_report())
    other_review = request_evidence_review(
        store, "session-1", assessment["payload"]["assessment_id"], other,
        "other-claim", ["ev-1"], requested_by="researcher",
        rationale="Review a different claim.",
    )
    before = store.read_events("session-1")
    try:
        record_durable_transition(
            store, "session-1", registry, "claim-1", "supported",
            actor="review-board", rationale="Mismatched review request.",
            evidence_ids=["ev-1"],
            review_request_id=other_review["payload"]["review_request_id"],
        )
    except ValueError as exc:
        assert "claim does not match" in str(exc)
    else:
        raise AssertionError("mismatched review request was accepted")
    assert store.read_events("session-1") == before
    assert review["payload"]["claim_id"] == "claim-1"


def test_reproduced_requires_distinct_reproduction_record_and_replays(tmp_path):
    store = ResearchEventStore(tmp_path / "events.sqlite3")
    registry = make_registry()
    review = make_review(store, registry)
    start_reviewed_claim(store, registry)
    _, supported = record_durable_transition(
        store, "session-1", registry, "claim-1", "supported",
        actor="review-board", rationale="Review completed.",
        evidence_ids=["ev-1"],
        review_request_id=review["payload"]["review_request_id"],
    )
    try:
        record_durable_transition(
            store, "session-1", registry, "claim-1", "reproduced",
            actor="replicator", rationale="Attempt without reproduction record.",
            evidence_ids=["ev-1"],
            review_request_id=review["payload"]["review_request_id"],
        )
    except ValueError as exc:
        assert "reproduction record" in str(exc)
    else:
        raise AssertionError("reproduced transition without record was accepted")

    event, replayed = record_durable_transition(
        store, "session-1", registry, "claim-1", "reproduced",
        actor="independent-replicator", rationale="Independent reproduction record reviewed.",
        evidence_ids=["ev-1"], reproduction_record="campaign-run-1",
        review_request_id=review["payload"]["review_request_id"],
    )
    assert event["payload"]["reproduction_record"] == "campaign-run-1"
    assert replayed.claim("claim-1")["status"] == "reproduced"
    assert replay_tect_controller(store, "session-1", registry).history() == replayed.history()
    assert supported.claim("claim-1")["status"] == "supported"


def test_duplicate_proposal_and_invalid_transition_do_not_append(tmp_path):
    store = ResearchEventStore(tmp_path / "events.sqlite3")
    registry = make_registry()
    propose_durable_claim(
        store, "session-1", registry, "claim-1",
        actor="researcher", rationale="Initial proposal.",
    )
    before = store.read_events("session-1")
    try:
        propose_durable_claim(
            store, "session-1", registry, "claim-1",
            actor="researcher", rationale="Duplicate proposal.",
        )
    except ValueError as exc:
        assert "duplicate claim" in str(exc)
    else:
        raise AssertionError("duplicate proposal was accepted")
    try:
        record_durable_transition(
            store, "session-1", registry, "claim-1", "supported",
            actor="reviewer", rationale="Skip the required review state.",
            evidence_ids=["ev-1"],
        )
    except ValueError:
        pass
    else:
        raise AssertionError("invalid state transition was accepted")
    assert store.read_events("session-1") == before


def test_replay_fails_closed_on_invalid_durable_transition(tmp_path):
    store = ResearchEventStore(tmp_path / "events.sqlite3")
    registry = make_registry()
    propose_durable_claim(
        store, "session-1", registry, "claim-1",
        actor="researcher", rationale="Initial proposal.",
    )
    history = store.read_events("session-1")
    event = {
        "sequence": len(history),
        "event_type": TRANSITION_EVENT,
        "payload": {
            "claim_id": "claim-1",
            "action": "supported",
            "actor": "reviewer",
            "rationale": "Bypass review.",
            "evidence_ids": ["ev-1"],
            "reproduction_record": "",
            "occurred_at": "2026-12-28T00:00:00Z",
        },
        "previous_digest": history[-1]["event_digest"],
    }
    from imia.research_event_store import event_digest
    event["event_digest"] = event_digest(event)
    store.append_event("session-1", event)
    try:
        replay_tect_controller(store, "session-1")
    except ValueError:
        pass
    else:
        raise AssertionError("invalid lifecycle history was replayed")


def test_concurrent_append_invalidates_stale_tect_preflight(tmp_path, monkeypatch):
    from imia.research_event_store import ResearchEventIntegrityError, event_digest

    store = ResearchEventStore(tmp_path / "events.sqlite3")
    registry = make_registry()
    original_append = store.append_event
    injected = False

    def append_with_interleaving(session_id, event):
        nonlocal injected
        if not injected:
            injected = True
            concurrent = {
                "sequence": 0,
                "event_type": "CONCURRENT_NON_TECT_EVENT",
                "payload": {"source": "race-injection"},
                "previous_digest": "0" * 64,
            }
            concurrent["event_digest"] = event_digest(concurrent)
            original_append(session_id, concurrent)
        return original_append(session_id, event)

    monkeypatch.setattr(store, "append_event", append_with_interleaving)
    try:
        propose_durable_claim(
            store, "session-1", registry, "claim-1",
            actor="researcher", rationale="Proposal raced with another writer.",
        )
    except ResearchEventIntegrityError:
        pass
    else:
        raise AssertionError("stale TECT preflight was appended after concurrent write")

    history = store.read_events("session-1")
    assert len(history) == 1
    assert history[0]["event_type"] == "CONCURRENT_NON_TECT_EVENT"
    assert replay_tect_controller(store, "session-1").history() == ()


def test_governed_replay_requires_registry_and_detects_registry_drift(tmp_path):
    store = ResearchEventStore(tmp_path / "events.sqlite3")
    registry = make_registry()
    review = make_review(store, registry)
    start_reviewed_claim(store, registry)
    record_durable_transition(
        store, "session-1", registry, "claim-1", "supported",
        actor="review-board", rationale="Evidence reviewed.",
        evidence_ids=["ev-1"],
        review_request_id=review["payload"]["review_request_id"],
    )

    try:
        replay_tect_controller(store, "session-1")
    except ValueError as exc:
        assert "CampaignEvidenceRegistry is required" in str(exc)
    else:
        raise AssertionError("governed replay without registry was accepted")

    # Simulate a restored registry whose same evidence ID now resolves to
    # different content. The old event remains intact; replay must quarantine it.
    registry.evidence["ev-1"] = EvidenceRecord.now(
        evidence_id="ev-1",
        source_id="module-13-fixture",
        locator="https://example.invalid/module-13/evidence.json",
        evidence_type="computational-output",
        method="controlled-test-fixture",
        description="Changed evidence record.",
    )
    try:
        replay_tect_controller(store, "session-1", registry)
    except ValueError as exc:
        assert "snapshot changed" in str(exc) or "evidence changed" in str(exc)
    else:
        raise AssertionError("replay accepted changed CampaignEvidenceRegistry")
    assert store.verify("session-1")["valid"] is True
