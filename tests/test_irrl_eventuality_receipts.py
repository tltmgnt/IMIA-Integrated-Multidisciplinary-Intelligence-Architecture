

def complete_review(tmp_path):
    from tests.test_eventuality_review_gateway import make_request

    store, registry, request, gateway = make_request(tmp_path)
    invitation = gateway.create_invitation_from_evidence_review_request(
        research_event_store=store, session_id="session-1",
        review_request_id=request["payload"]["review_request_id"],
        invitation_id="invite-complete", campaign_id="p-vs-np",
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
                   "description": "Reviewed the bounded artifact."},),
        build_outcome="REPRODUCED", experiment_outcome="NOT_RUN",
        mathematical_assessment="NOT_ASSESSED",
        conclusion="The scoped artifact review completed.",
        limitations=("No asymptotic theorem is established.",),
    )
    audit = gateway.record_independent_audit(
        audit_id="audit-1", review_id="review-1", auditor_id="auditor-1",
        report_digest=submitted["report_digest"], outcome="COMPLETE",
        findings=("Report digest and cited evidence references checked.",),
    )
    decision = gateway.record_governance_decision(
        decision_id="decision-1", review_id="review-1",
        governance_actor="governor-1", decision="ACCEPTED_AS_REVIEW",
        rationale="The review process and independent audit are complete.",
    )
    return store, gateway, persist_irrl_adjudication


def test_irrl_adjudication_receipt_is_durable_and_non_promoting(tmp_path):
    store, gateway, persist = complete_review(tmp_path)
    event = persist(store, "session-1", gateway, "review-1")
    assert event["event_type"] == "IRRL_ADJUDICATION_RECEIPT_RECORDED"
    assert event["payload"]["governance_decision"] == "ACCEPTED_AS_REVIEW"
    assert event["payload"]["claim_state_transition"] == "NONE"
    assert event["payload"]["evidence_promotion"] == "NOT_AUTHORIZED"
    assert event["payload"]["scientific_truth_established"] is False
    assert store.verify("session-1")["valid"] is True


def test_irrl_adjudication_receipt_is_idempotent(tmp_path):
    store, gateway, persist = complete_review(tmp_path)
    first = persist(store, "session-1", gateway, "review-1")
    second = persist(store, "session-1", gateway, "review-1")
    assert first == second
    assert len([e for e in store.read_events("session-1")
                if e["event_type"] == "IRRL_ADJUDICATION_RECEIPT_RECORDED"]) == 1


def test_irrl_adjudication_receipt_rejects_incomplete_audit(tmp_path):
    store, registry, request, gateway = make_request(tmp_path)
    invitation = gateway.create_invitation_from_evidence_review_request(
        research_event_store=store, session_id="session-1",
        review_request_id=request["payload"]["review_request_id"],
        invitation_id="invite-incomplete", campaign_id="p-vs-np",
        authors=("author-1",), scope=("sat_witness_review",),
    )
    gateway.register_reviewer(
        reviewer_id="reviewer-2", expertise=("sat_witness_review",),
        identity_assurance="SELF_ATTESTED", conflict_declaration="DECLARED_NONE",
    )
    assignment = gateway.assign(
        review_id="review-2", invitation_id=invitation["invitation_id"],
        reviewer_id="reviewer-2",
    )
    submitted = gateway.submit_report(
        report_id="report-2", review_id="review-2", reviewer_id="reviewer-2",
        dossier_revision=assignment["dossier_revision"],
        dossier_digest=assignment["dossier_digest"],
        scope=("sat_witness_review",),
        findings=({"finding_id": "finding-2", "evidence_ids": ["ev-1"]},),
        build_outcome="INCONCLUSIVE", experiment_outcome="NOT_RUN",
        mathematical_assessment="NOT_ASSESSED", conclusion="Inconclusive.",
        limitations=("Insufficient reproduction.",),
    )
    gateway.record_independent_audit(
        audit_id="audit-2", review_id="review-2", auditor_id="auditor-2",
        report_digest=submitted["report_digest"], outcome="INCOMPLETE",
        findings=("Required checks remain incomplete.",),
    )
    with pytest.raises(Exception, match="review must have a report"):
        from imia.irrl_eventuality_receipts import persist_irrl_adjudication
        persist_irrl_adjudication(store, "session-1", gateway, "review-2")
    assert not any(e["event_type"] == "IRRL_ADJUDICATION_RECEIPT_RECORDED"
                   for e in store.read_events("session-1"))
