import json
from pathlib import Path
import pytest
from jsonschema import Draft202012Validator
from imia.eire_omega import *

def ev(**kw):
    d=dict(event_id="e1",event_type="source_retracted",severity=Severity.CRITICAL,
        source_id="publisher-a",scope=("module-1",),probability=.2,probability_interval=(.1,.3),
        impact=4,exposure=3,model_id="model-a",shared_dependency_ids=("dep-a",),
        assumption_ids=("asm-1",),idempotency_key="key-1")
    d.update(kw); return Event(**d)

def test_risk_interval():
    r=assess_risk(ev()); assert r["expected_risk"]==pytest.approx(2.4)
    assert r["lower_bound"]==pytest.approx(1.2)
    assert r["upper_bound"]==pytest.approx(3.6)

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
    e=ev(severity=Severity.RECOVERABLE,state=EventState.VERIFYING)
    with pytest.raises(ValueError): transition_event(e,EventState.CLOSED)
    assert transition_event(e,EventState.CLOSED,["test://run/1"]).state is EventState.CLOSED

def test_invalid_transition_rejected():
    with pytest.raises(ValueError): transition_event(ev(),EventState.CLOSED)

def test_shared_model_flags_common_cause_risk():
    a=ev(); b=ev(event_id="e2",source_id="other",shared_dependency_ids=("different",))
    assert detect_correlated_failures([a,b])[0]["status"]=="CORRELATED_OR_COMMON_CAUSE_RISK"

def test_missing_dependency_metadata_does_not_prove_independence():
    a=ev(model_id=None,shared_dependency_ids=(),assumption_ids=())
    b=ev(event_id="e2",source_id="publisher-b",model_id=None,shared_dependency_ids=(),assumption_ids=())
    assert detect_correlated_failures([a,b])[0]["status"]=="INDEPENDENCE_NOT_ESTABLISHED"

def test_deadline_requires_timezone_and_detects_overdue():
    assert temporal_status("2026-12-26T10:00:00Z","2026-12-26T09:00:00+00:00")=="OVERDUE"
    with pytest.raises(ValueError): temporal_status("2026-12-26T10:00:00","2026-12-26T11:00:00Z")

def test_recovery_requires_determinism_and_reconciliation():
    RecoveryPlan("k","checkpoint://a",2,True,checkpoint_digest="a"*64,external_effects_reconciled=True).validate()
    with pytest.raises(ValueError): RecoveryPlan("k","checkpoint://a",2,True,checkpoint_digest="a"*64,external_effects_reconciled=False).validate()
    with pytest.raises(ValueError): RecoveryPlan("k","checkpoint://a",2,True,checkpoint_digest=None,external_effects_reconciled=True).validate()

def test_sqlite_journal_idempotency_and_replay(tmp_path):
    store=SQLiteEventStore(tmp_path/"events.sqlite"); e=ev()
    assert store.append(e) is True and store.append(e) is False
    assert len(store.replay())==1 and store.head_sequence()==1

def test_durable_checkpoint_round_trip_and_tamper_detection(tmp_path):
    store=SQLiteEventStore(tmp_path/"checkpoint.sqlite")
    saved=store.save_checkpoint("cp-1",{"cursor":7,"state":"recoverable"})
    loaded=store.load_checkpoint("cp-1",saved["digest"])
    assert loaded["state"]=={"cursor":7,"state":"recoverable"}
    with pytest.raises(ValueError): store.load_checkpoint("cp-1","0"*64)

def test_unknown_event_discovery_requires_review_and_does_not_authorize_policy():
    registry={"events":[{"event":"known_event"}]}
    found=discover_unregistered_events([{"event_type":"new_failure","source_id":"agent-a","evidence_ref":"ev-1"}],registry)
    assert found[0]["status"]=="DISCOVERY_CANDIDATE_REQUIRES_REVIEW"
    assert found[0]["policy_change_authorized"] is False and found[0]["probability"] is None

def test_policy_change_is_proposal_only():
    proposal=propose_policy_change({"severity":4},{"severity":3},"reviewed false positive")
    assert proposal["status"]=="PROPOSED_REQUIRES_INDEPENDENT_REVIEW" and proposal["auto_apply"] is False

def test_temporal_freshness_state():
    r=assess_temporal_state("2026-12-26T10:00:00Z",None,"2026-12-26T09:59:00Z",300)
    assert r["freshness_status"]=="FRESH"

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
        {"id":"E1","category":"research","event":"source_down","severity":3,"response":"quarantine"},
        {"id":"E1","category":"research","event":"source_down","severity":3,"response":"quarantine"},
        {"id":"E2","category":"software","event":"build_failed","severity":2}]}
    errors=validate_registry(r)
    assert any("duplicate" in e for e in errors) and any("response is required" in e for e in errors)


def test_committed_event_registry_is_valid_and_nontrivial():
    registry_path=Path(__file__).parents[1]/"event_engine"/"event_registry.json"
    registry=json.loads(registry_path.read_text(encoding="utf-8"))
    assert validate_registry(registry)==[]
    assert len(registry["events"])>=50


def test_critical_event_must_be_contained_before_classification():
    critical=ev(severity=Severity.CRITICAL)
    with pytest.raises(ValueError,match="must be contained"):
        transition_event(critical,EventState.CLASSIFIED)
    contained=transition_event(critical,EventState.CONTAINED,containment_refs=["evidence://containment/e1"])
    assert contained.state is EventState.CONTAINED
    classified=transition_event(contained,EventState.INVESTIGATING)
    assert classified.state is EventState.INVESTIGATING

 
def test_critical_event_cannot_be_constructed_as_already_classified_or_rejected():
    for state in (EventState.CLASSIFIED, EventState.REJECTED):
        with pytest.raises(ValueError, match="must be contained"):
            ev(state=state)
    with pytest.raises(ValueError, match="must be contained"):
        ev(severity=Severity.MINOR, state=EventState.CLASSIFIED,
           metadata={"integrity_compromised": True})
    with pytest.raises(ValueError, match="containment evidence"):
        ev(state=EventState.INVESTIGATING)
    with pytest.raises(ValueError, match="containment evidence"):
        ev(state=EventState.CONTAINED)

 
def test_critical_containment_transition_requires_evidence_reference():
    critical=ev()
    with pytest.raises(ValueError, match="containment requires evidence"):
        transition_event(critical,EventState.CONTAINED)
    contained=transition_event(critical,EventState.CONTAINED,
        containment_refs=["evidence://containment/e1"])
    assert contained.metadata["containment_evidence_refs"] == ["evidence://containment/e1"]
    assert transition_event(contained,EventState.INVESTIGATING).state is EventState.INVESTIGATING

 
def test_containment_evidence_is_serialized_as_a_contract_field():
    contained=transition_event(ev(),EventState.CONTAINED,
        containment_refs=["evidence://containment/e1"])
    assert contained.to_dict()["containment_evidence_refs"] == ["evidence://containment/e1"]

 
def test_event_schema_enforces_critical_containment_evidence():
    schema_path=Path(__file__).parents[1]/"schemas"/"eire-event.schema.json"
    schema=json.loads(schema_path.read_text(encoding="utf-8"))
    validator=Draft202012Validator(schema)
    detected=ev().to_dict()
    assert validator.is_valid(detected)
    contained=transition_event(ev(),EventState.CONTAINED,
        containment_refs=["evidence://containment/e1"]).to_dict()
    assert validator.is_valid(contained)
    missing_refs=dict(detected,state="INVESTIGATING")
    assert not validator.is_valid(missing_refs)
    classified=dict(detected,state="CLASSIFIED")
    assert not validator.is_valid(classified)
