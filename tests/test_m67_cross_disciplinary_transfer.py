import pytest
from m67_cross_disciplinary_transfer import (
    Finding, TransferCandidate, TargetObservation, CrossDisciplinaryTransferEngine
)

@pytest.fixture
def engine(tmp_path):
    e=CrossDisciplinaryTransferEngine(tmp_path/"m67.db")
    e.register_finding(Finding("f1","biology","feedback-regulation",{"feedback":1.0,"delay":.8},"Negative feedback stabilizes a dynamic system.",("stable environment",),"SUPPORTED",("paper:1",)))
    return e

def candidate():
    return TransferCandidate("c1","f1","engineering",{"feedback":"feedback","delay":"delay"},"A feedback controller may stabilize the target process.",{"low":1.0,"high":2.0},("low","high"))

def test_proposal_is_candidate_not_accepted(engine):
    r=engine.propose(candidate(),{"feedback":1.0,"delay":.8})
    assert r["status"]=="REVIEWABLE_CANDIDATE"
    assert "does not transfer" in r["limitations"][2]

def test_receiving_domain_validation_supports_tested_conditions(engine):
    engine.propose(candidate(),{"feedback":1.0,"delay":.8})
    r=engine.validate("c1",[TargetObservation("low",1.0,1.02,"dataset:a"),TargetObservation("high",2.0,1.98,"dataset:b")],.05)
    assert r["status"]=="SUPPORTED_IN_TESTED_CONDITIONS"
    assert r["n"]==2

def test_counterexample_contradicts_transfer(engine):
    engine.propose(candidate(),{"feedback":1.0,"delay":.8})
    r=engine.validate("c1",[TargetObservation("low",1.0,4.0,"d1"),TargetObservation("high",2.0,2.0,"d2")],.1)
    assert r["status"]=="CONTRADICTED_IN_TESTED_CONDITIONS"

def test_insufficient_observations_are_inconclusive(engine):
    engine.propose(candidate(),{"feedback":1.0,"delay":.8})
    r=engine.validate("c1",[TargetObservation("low",1.0,1.0,"d1")],.1,minimum_observations=2)
    assert r["status"]=="INCONCLUSIVE"

def test_rejects_missing_mapping_and_invalid_likelihood_inputs(engine):
    c=TransferCandidate("bad","f1","engineering",{"absent":"delay"},"hypothesis",{"x":1.0},("x",))
    with pytest.raises(ValueError): engine.propose(c,{"delay":1.0})

def test_history_preserves_proposal_and_assessment(engine):
    engine.propose(candidate(),{"feedback":1.0,"delay":.8})
    engine.validate("c1",[TargetObservation("low",1.0,1.0,"d1"),TargetObservation("high",2.0,2.0,"d2")],.1)
    events=engine.history()
    assert [x["event_type"] for x in events]==["FINDING_REGISTERED","TRANSFER_PROPOSED","TARGET_DOMAIN_ASSESSMENT"]

def test_unknown_source_rejected(engine):
    c=TransferCandidate("c2","missing","engineering",{"x":"x"},"hypothesis",{"x":1.0},("x",))
    with pytest.raises(KeyError): engine.propose(c,{"x":1.0})
