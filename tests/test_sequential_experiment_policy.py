import pytest
from imia.active_learning import ExperimentCandidate
from imia.sequential_experiment_policy import build_sequential_experiment_policy

def candidates():
    return [
        ExperimentCandidate("test-a",{"A":{"yes":.9,"no":.1},"B":{"yes":.1,"no":.9}},cost=2),
        ExperimentCandidate("test-b",{"A":{"yes":.8,"no":.2},"B":{"yes":.2,"no":.8}},cost=1),
    ]

def test_conditional_policy_tree_and_no_execution():
    result=build_sequential_experiment_policy(priors={"A":.5,"B":.5},candidates=candidates(),budget=3,max_steps=2,approval_ids={"test-a":"a","test-b":"b"})
    root=result["policy"]
    assert root["status"]=="RECOMMENDED_NOT_EXECUTED" and root["experiment_id"]=="test-a"
    assert set(root["branches"])=={"yes","no"}
    assert all(b["next_policy"]["status"]=="RECOMMENDED_NOT_EXECUTED" for b in root["branches"].values())
    assert result["execution_status"]=="NOT_EXECUTED" and result["budget_spent"]==0

def test_missing_approval_waits_and_lists_pending():
    result=build_sequential_experiment_policy(priors={"A":.5,"B":.5},candidates=candidates(),budget=3,max_steps=2,approval_ids={})
    assert result["policy"]["status"]=="WAITING_FOR_HUMAN_AUTHORIZATION"
    assert result["policy"]["pending_approval_experiment_ids"]==["test-a","test-b"]

def test_budget_and_step_stops():
    limited=build_sequential_experiment_policy(priors={"A":.5,"B":.5},candidates=candidates(),budget=1.5,max_steps=2,approval_ids={"test-a":"a","test-b":"b"})
    assert limited["policy"]["experiment_id"]=="test-b"
    one=build_sequential_experiment_policy(priors={"A":.5,"B":.5},candidates=candidates(),budget=5,max_steps=1,approval_ids={"test-a":"a","test-b":"b"})
    assert all(b["next_policy"]["stop_reason"]=="MAX_STEPS_REACHED" for b in one["policy"]["branches"].values())

def test_rejects_bad_budget_unknown_approval_and_node_explosion():
    with pytest.raises(ValueError,match="budget"):
        build_sequential_experiment_policy(priors={"A":.5,"B":.5},candidates=candidates(),budget=float("inf"),max_steps=2,approval_ids={})
    with pytest.raises(ValueError,match="unknown experiments"):
        build_sequential_experiment_policy(priors={"A":.5,"B":.5},candidates=candidates(),budget=3,max_steps=2,approval_ids={"missing":"x"})
    with pytest.raises(ValueError,match="max_policy_nodes"):
        build_sequential_experiment_policy(priors={"A":.5,"B":.5},candidates=candidates(),budget=3,max_steps=2,approval_ids={"test-a":"a","test-b":"b"},max_policy_nodes=1)

def test_non_positive_utility_stops():
    candidate=ExperimentCandidate("exp",{"A":{"y":.9,"n":.1},"B":{"y":.1,"n":.9}},cost=1)
    result=build_sequential_experiment_policy(priors={"A":.5,"B":.5},candidates=[candidate],budget=2,max_steps=1,approval_ids={"exp":"ok"},cost_weight=10)
    assert result["policy"]["stop_reason"]=="NON_POSITIVE_NET_UTILITY"


def test_invalid_unapproved_candidate_is_still_validated():
    bad = ExperimentCandidate("bad", {
        "A": {"yes": 0.7, "no": 0.2},
        "B": {"yes": 0.2, "no": 0.8},
    })
    with pytest.raises(ValueError, match="sum to 1"):
        build_sequential_experiment_policy(
            priors={"A": 0.5, "B": 0.5},
            candidates=[bad],
            budget=3.0,
            max_steps=2,
            approval_ids={},
        )
