import pytest
from m66_adaptive_research import AdaptiveResearchEngine, CandidateExperiment

@pytest.fixture
def setup(tmp_path):
    engine=AdaptiveResearchEngine(tmp_path/"m66.db")
    exps=[
      CandidateExperiment("strong",{"a":{"H1":.9,"H2":.1},"b":{"H1":.1,"H2":.9}},cost=2),
      CandidateExperiment("weak",{"yes":{"H1":.6,"H2":.4},"no":{"H1":.4,"H2":.6}},cost=1),
      CandidateExperiment("unavailable",{"a":{"H1":.9,"H2":.1},"b":{"H1":.1,"H2":.9}},feasible=False)]
    engine.start("cycle-1",{"H1":.5,"H2":.5},exps,budget=3)
    return engine,exps

def test_recommend_observe_then_adapt(setup):
    e,exps=setup
    first=e.recommend("cycle-1")
    assert first["recommendation"]["experiment_id"]=="strong"
    observed=e.observe("cycle-1","strong","a","dataset:run-01")
    assert observed["posterior_after"]["H1"]==pytest.approx(.9)
    second=e.recommend("cycle-1")
    assert second["recommendation"]["experiment_id"]=="weak"
    assert e.state("cycle-1")["spent"]==2

def test_preserves_negative_or_surprising_outcome(setup):
    e,_=setup; e.recommend("cycle-1")
    result=e.observe("cycle-1","strong","b")
    assert result["posterior_after"]["H2"]==pytest.approx(.9)
    assert len(e.history("cycle-1"))>=3

def test_cannot_observe_unplanned_or_twice(setup):
    e,_=setup
    with pytest.raises(ValueError): e.observe("cycle-1","strong","a")
    e.recommend("cycle-1"); e.observe("cycle-1","strong","a")
    with pytest.raises(ValueError): e.observe("cycle-1","strong","a")

def test_rejects_impossible_observation(setup):
    e,_=setup; e.recommend("cycle-1")
    with pytest.raises(ValueError): e.observe("cycle-1","strong","unknown")

def test_session_is_persistent(tmp_path):
    path=tmp_path/"persistent.db"
    e=AdaptiveResearchEngine(path)
    e.start("s",{"A":.5,"B":.5},[CandidateExperiment("x",{"0":{"A":.8,"B":.2},"1":{"A":.2,"B":.8}})],1)
    e.recommend("s")
    reopened=AdaptiveResearchEngine(path)
    assert reopened.state("s")["experiments"][0]["status"]=="PLANNED"

def test_budget_and_exhaustion(tmp_path):
    e=AdaptiveResearchEngine(tmp_path/"m.db")
    e.start("s",{"A":.5,"B":.5},[CandidateExperiment("x",{"0":{"A":.8,"B":.2},"1":{"A":.2,"B":.8}},cost=2)],1)
    assert e.recommend("s")["recommendation"] is None
