import pytest
from imia.eire_omega import *

def ev(**kw):
    d=dict(event_id="e1",event_type="source_retracted",severity=Severity.CRITICAL,
        source_id="publisher-a",scope=("module-1",),probability=.2,probability_interval=(.1,.3),
        impact=4,exposure=3,model_id="model-a",shared_dependency_ids=("dep-a",),
        assumption_ids=("asm-1",),idempotency_key="key-1")
    d.update(kw); return Event(**d)

def test_risk_interval():
    r=assess_risk(ev()); assert r["expected_risk"]==pytest.approx(2.4)
    assert (r["lower_bound"],r["upper_bound"])==(pytest.approx(1.2),pytest.approx(3.6))

def test_unknown_probability_stays_unknown():
    r=assess_risk(ev(probability=None,probability_interval=None))
    assert r["status"]=="UNQUANTIFIED" and r["expected_risk"] is None

def test_bad_probability_interval_rejected():
    with pytest.raises(ValueError): ev(probability=.8,probability_interval=(.1,.4))

def test_critical_event_contained_and_escalated():
    r=classify_response(ev()); assert r["action"]=="CONTAIN_AND_ESCALATE"
    assert r["human_approval_required"] and not r["automatic_claim_promotion"]

def test_integrity_event_fails_closed_even_at_low_severity():
    r=classify_response(ev(severity=Severity.MINOR,metadata={"integrity_compromised":True}))
    assert r["human_approval_required"]

def test_dependency_transitive_closure():
    g={"lesson":["exercise"],"exercise":["exam"],"exam":["gradebook"]}
    assert affected_components(g,["lesson"])==["exam","exercise","gradebook","lesson"]

def test_closure_requires_verification():
    e=ev(state=EventState.VERIFYING)
    with pytest.raises(ValueError): transition_event(e,EventState.CLOSED)
    assert transition_event(e,EventState.CLOSED,["test://run/1"]).state is EventState.CLOSED

def test_invalid_transition_rejected():
    with pytest.raises(ValueError): transition_event(ev(),EventState.CLOSED)

def test_shared_model_flags_common_cause_risk():
    a=ev(); b=ev(event_id="e2",source_id="other",shared_dependency_ids=("different",))
    assert detect_correlated_failures([a,b])[0]["status"]=="CORRELATED_OR_COMMON_CAUSE_RISK"

def test_missing_dependency_metadata_does_not_prove_independence():
    a=ev(model_id=None,shared_dependency_ids=(),assumption_ids=())
    b=ev(event_id="e2",model_id=None,shared_dependency_ids=(),assumption_ids=())
    assert detect_correlated_failures([a,b])[0]["status"]=="INDEPENDENCE_NOT_ESTABLISHED"

def test_deadline_requires_timezone_and_detects_overdue():
    assert temporal_status("2026-12-26T10:00:00Z","2026-12-26T09:00:00+00:00")=="OVERDUE"
    with pytest.raises(ValueError): temporal_status("2026-12-26T10:00:00","2026-12-26T11:00:00Z")

def test_recovery_requires_determinism_and_reconciliation():
    RecoveryPlan("k","checkpoint://a",2,True,True).validate()
    with pytest.raises(ValueError): RecoveryPlan("k","checkpoint://a",2,True,False).validate()

def test_sqlite_journal_idempotency_and_replay(tmp_path):
    store=SQLiteEventStore(tmp_path/"events.sqlite"); e=ev()
    assert store.append(e) is True and store.append(e) is False
    assert len(store.replay())==1 and store.head_sequence()==1

def test_claim_promotion_requires_all_external_gates():
    assert authorize_claim_promotion(evidence_verified=True,independent_review_complete=True,
        human_authorized=True,unresolved_critical_events=0)["authorized"]
    assert not authorize_claim_promotion(evidence_verified=True,independent_review_complete=True,
        human_authorized=False,unresolved_critical_events=0)["authorized"]

def test_compound_scenarios_are_hypotheses_with_unknown_probability():
    s=discover_compound_scenarios([ev(),ev(event_id="e2",event_type="agent_crash")])[0]
    assert s["status"]=="HYPOTHESIS_REQUIRES_SIMULATION" and s["probability"] is None

def test_registry_validation():
    r={"schema":"imia.eire.registry.v1","events":[
        {"id":"E1","category":"research","response":"quarantine"},
        {"id":"E1","category":"research","response":"quarantine"},
        {"id":"E2","category":"software"}]}
    errors=validate_registry(r)
    assert any("duplicate" in e for e in errors) and any("response is required" in e for e in errors)
