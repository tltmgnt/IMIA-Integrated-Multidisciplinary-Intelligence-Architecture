import json
import pytest
from m65_experiment_design import Experiment, ExperimentDesignEngine

@pytest.fixture
def candidates():
    return [
      Experiment("spectroscopy",{"red":{"H1":.9,"H2":.1},"blue":{"H1":.1,"H2":.9}},cost=2,risk=.1,rationale="Separates predicted spectra."),
      Experiment("weak-test",{"yes":{"H1":.6,"H2":.4},"no":{"H1":.4,"H2":.6}},cost=1),
      Experiment("unavailable",{"a":{"H1":.99,"H2":.01},"b":{"H1":.01,"H2":.99}},feasible=False)]

def test_design_ranks_information_and_respects_budget(tmp_path,candidates):
    e=ExperimentDesignEngine(tmp_path/"m65.db")
    r=e.design("d1",{"H1":.5,"H2":.5},candidates,2)
    assert r["selected_experiments"][0]["experiment_id"]=="spectroscopy"
    assert r["estimated_cost"]<=2 and r["expected_information_gain_bits"]>0

def test_bayesian_update(tmp_path,candidates):
    e=ExperimentDesignEngine(tmp_path/"m65.db"); e.design("d1",{"H1":.5,"H2":.5},candidates,2)
    r=e.update("d1",candidates[0],"red")
    assert r["posterior"]["H1"]==pytest.approx(.9)
    assert r["posterior"]["H2"]==pytest.approx(.1)
    assert "not proof" in r["interpretation"]

def test_rejects_invalid_priors_and_likelihoods(tmp_path,candidates):
    e=ExperimentDesignEngine(tmp_path/"m65.db")
    with pytest.raises(ValueError): e.design("x",{"H1":0,"H2":0},candidates,2)
    bad=Experiment("bad",{"x":{"H1":.2,"H2":.2}})
    with pytest.raises(ValueError): e.design("y",{"H1":.5,"H2":.5},[bad],2)

def test_zero_probability_observation_rejected(tmp_path,candidates):
    e=ExperimentDesignEngine(tmp_path/"m65.db"); e.design("d1",{"H1":.5,"H2":.5},candidates,2)
    impossible=Experiment("spectroscopy",{"red":{"H1":0,"H2":0},"blue":{"H1":1,"H2":1}})
    with pytest.raises(ValueError): e.update("d1",impossible,"red")

def test_history_persists(tmp_path,candidates):
    e=ExperimentDesignEngine(tmp_path/"m65.db"); e.design("d1",{"H1":.5,"H2":.5},candidates,2)
    assert e.history()[0]["design_id"]=="d1"
    json.dumps(e.history(),allow_nan=False)

def test_no_feasible_design(tmp_path,candidates):
    e=ExperimentDesignEngine(tmp_path/"m65.db")
    r=e.design("none",{"H1":.5,"H2":.5},candidates,0)
    assert r["status"]=="NO_FEASIBLE_POSITIVE_UTILITY_DESIGN"
