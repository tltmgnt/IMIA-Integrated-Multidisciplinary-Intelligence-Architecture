import pytest
from imia.proof_lifecycle import ProofLifecycleLedger
from imia.proof_registry import AxiomAuditEvidence, Assumption, Claim, Dependency, FormalCheckEvidence, ProofRegistry, TheoremClaimTraceability
H1,H2,H3="1"*64,"2"*64,"3"*64

def make_registry():
    return ProofRegistry(
      claims=[Claim("C1","Theorem one","SUPPORTED"),Claim("C2","Dependent theorem","REPRODUCED")],
      assumptions=[Assumption("A1","Continuity")],dependencies=[Dependency("C1","C2","uses_result")],
      formal_checks=[FormalCheckEvidence("FC1","C1","one","FORMAL_CHECK_PASSED",H1,{}),
                     FormalCheckEvidence("FC2","C2","two","FORMAL_CHECK_PASSED",H2,{})],
      traceability_reviews=[TheoremClaimTraceability("TR1","C1","FC1","APPROVED",True,"reviewer","R1","explicit",("A1",),H1)],
      axiom_audits=[AxiomAuditEvidence("AX1","FC1","AXIOM_AUDIT_COMPLETE",H1,H3,("Classical.choice",))])

def event(**overrides):
    v={"event_id":"EV1","entity_type":"assumption","entity_id":"A1","change_kind":"MODIFIED",
       "old_digest":H1,"new_digest":H2,"occurred_at":"2026-12-01T10:00:00Z",
       "detected_at":"2026-12-01T10:05:00+00:00","provenance":"source:registry-change-17",
       "reason":"assumption revised"}
    v.update(overrides)
    return v

def test_change_queues_impacted_targets_and_preserves_claim_state():
    registry=make_registry(); before=[c.status for c in registry.claims]; ledger=ProofLifecycleLedger()
    result=ledger.process_change(registry,event())
    assert result["status"]=="IMPACT_ANALYSIS_COMPLETE"
    assert {x["target_id"] for x in ledger.queue()}=={"C1","FC1","AX1"}
    assert [c.status for c in registry.claims]==before
    assert ledger.snapshots("impacted_claim_ids","C1")[0]["historical_claim_state_preserved"]

def test_duplicate_event_is_idempotent():
    ledger=ProofLifecycleLedger(); first=ledger.process_change(make_registry(),event())
    second=ledger.process_change(make_registry(),event())
    assert second["status"]=="DUPLICATE_EVENT_NOOP"
    assert second["queue_ids"]==first["queue_ids"] and len(ledger.event_history())==1

def test_conflicting_duplicate_id_rejected():
    ledger=ProofLifecycleLedger(); ledger.process_change(make_registry(),event())
    with pytest.raises(ValueError,match="different content"):
        ledger.process_change(make_registry(),event(reason="conflict"))

@pytest.mark.parametrize("field,value",[("occurred_at","2026-12-01T10:00:00"),("detected_at","not-a-date")])
def test_timestamps_require_timezone(field,value):
    with pytest.raises(ValueError):
        ProofLifecycleLedger().process_change(make_registry(),event(**{field:value}))

def test_late_arrivals_order_by_occurrence_time():
    ledger=ProofLifecycleLedger()
    ledger.process_change(make_registry(),event(event_id="EV-LATE",occurred_at="2026-11-30T10:00:00Z"))
    ledger.process_change(make_registry(),event(event_id="EV-EARLY",occurred_at="2026-11-29T10:00:00Z"))
    assert [x["event"]["event_id"] for x in ledger.event_history()]==["EV-EARLY","EV-LATE"]

def test_explicit_start_and_reviewed_completion():
    ledger=ProofLifecycleLedger(); qid=ledger.process_change(make_registry(),event())["queue_ids"][0]
    with pytest.raises(ValueError,match="in progress"):
        ledger.complete(qid,outcome="REVALIDATED",at="2026-12-02T10:00:00Z",result_digest=H3,reviewer="r",rationale="checked")
    ledger.start(qid,at="2026-12-02T09:00:00Z",actor="operator")
    assert ledger.complete(qid,outcome="REVALIDATED",at="2026-12-02T10:00:00Z",
      result_digest=H3,reviewer="reviewer",rationale="formal replay passed")["state"]=="REVALIDATED"
    assert [x["state"] for x in ledger.transition_history(qid)]==["REVALIDATION_REQUIRED","REVALIDATION_IN_PROGRESS","REVALIDATED"]

@pytest.mark.parametrize("outcome",["REVALIDATION_FAILED","INDETERMINATE"])
def test_failure_and_indeterminate_are_explicit(outcome):
    ledger=ProofLifecycleLedger(); qid=ledger.process_change(make_registry(),event())["queue_ids"][0]
    ledger.start(qid,at="2026-12-02T09:00:00Z",actor="operator")
    ledger.complete(qid,outcome=outcome,at="2026-12-02T10:00:00Z",result_digest=H3,reviewer="r",rationale="reviewed")
    assert ledger.queue(state=outcome)[0]["state"]==outcome

def test_supersession_retains_history():
    ledger=ProofLifecycleLedger(); qid=ledger.process_change(make_registry(),event())["queue_ids"][0]
    ledger.supersede(qid,at="2026-12-02T10:00:00Z",reason="newer artifact")
    assert ledger.queue(state="SUPERSEDED") and len(ledger.transition_history(qid))==2

def test_invalid_event_does_not_create_record():
    ledger=ProofLifecycleLedger()
    with pytest.raises(ValueError): ledger.process_change(make_registry(),event(new_digest="bad"))
    assert ledger.event_history()==[]

def test_ledger_report_digest():
    ledger=ProofLifecycleLedger(); ledger.process_change(make_registry(),event())
    assert len(ledger.report()["ledger_digest"])==64
