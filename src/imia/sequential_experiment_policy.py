"""Sequential budget-aware experiment policy trees with explicit approval gates."""
from __future__ import annotations
import math
from collections.abc import Mapping, Sequence
from typing import Any
from imia.active_learning import ExperimentCandidate, rank_experiments

SCHEMA = "imia.sequential-experiment-policy.v1"

def build_sequential_experiment_policy(*, priors: Mapping[str, float],
    candidates: Sequence[ExperimentCandidate], budget: float, max_steps: int,
    approval_ids: Mapping[str, str], min_expected_information_gain_bits: float = 0.0,
    cost_weight: float = 0.0, risk_weight: float = 0.0, max_risk: float = 1.0,
    max_policy_nodes: int = 10000) -> dict[str, Any]:
    """Build conditional recommendation branches; never execute or spend."""
    if isinstance(budget, bool) or not isinstance(budget, (int,float)) or not math.isfinite(budget) or budget < 0:
        raise ValueError("budget must be finite and non-negative")
    if isinstance(max_steps,bool) or not isinstance(max_steps,int) or max_steps < 1:
        raise ValueError("max_steps must be a positive integer")
    if isinstance(max_policy_nodes,bool) or not isinstance(max_policy_nodes,int) or max_policy_nodes < 1:
        raise ValueError("max_policy_nodes must be a positive integer")
    if isinstance(min_expected_information_gain_bits,bool) or not isinstance(min_expected_information_gain_bits,(int,float)) or not math.isfinite(min_expected_information_gain_bits) or min_expected_information_gain_bits < 0:
        raise ValueError("minimum expected information gain must be finite and non-negative")
    if not isinstance(approval_ids,Mapping) or any(not isinstance(k,str) or not k.strip() or not isinstance(v,str) or not v.strip() for k,v in approval_ids.items()):
        raise ValueError("approval_ids must map non-empty experiment IDs to non-empty tokens")
    if not isinstance(candidates,Sequence) or isinstance(candidates,(str,bytes)) or not candidates or any(not isinstance(c,ExperimentCandidate) for c in candidates):
        raise ValueError("candidates must be a non-empty sequence of ExperimentCandidate values")
    ids=[c.experiment_id for c in candidates]
    if len(ids)!=len(set(ids)): raise ValueError("experiment IDs must be unique")
    unknown=set(approval_ids)-set(ids)
    if unknown: raise ValueError(f"approval IDs reference unknown experiments: {sorted(unknown)}")
    # Validate every candidate and the prior/model contract before filtering by approval or budget.
    rank_experiments(priors, candidates, cost_weight=cost_weight, risk_weight=risk_weight,
        max_cost=budget, max_risk=max_risk)
    nodes=0
    selected=set()
    def build(posterior, remaining, funds, depth):
        nonlocal nodes
        nodes += 1
        if nodes > max_policy_nodes: raise ValueError("policy tree exceeds max_policy_nodes; reduce max_steps or candidate outcome branching")
        if depth >= max_steps:
            return {"status":"STOPPED","stop_reason":"MAX_STEPS_REACHED","remaining_budget":funds,"depth":depth,"branches":{}}
        if not remaining:
            return {"status":"STOPPED","stop_reason":"NO_REMAINING_EXPERIMENTS","remaining_budget":funds,"depth":depth,"branches":{}}
        affordable=tuple(c for c in remaining if c.cost <= funds)
        if not affordable:
            return {"status":"STOPPED","stop_reason":"BUDGET_EXHAUSTED","remaining_budget":funds,"depth":depth,"branches":{}}
        approved=tuple(c for c in affordable if c.experiment_id in approval_ids)
        pending=[c.experiment_id for c in affordable if c.experiment_id not in approval_ids]
        if not approved:
            return {"status":"WAITING_FOR_HUMAN_AUTHORIZATION","stop_reason":"NO_APPROVED_AFFORDABLE_EXPERIMENT","pending_approval_experiment_ids":pending,"remaining_budget":funds,"depth":depth,"branches":{}}
        ranking=rank_experiments(posterior,approved,cost_weight=cost_weight,risk_weight=risk_weight,max_cost=funds,max_risk=max_risk)
        if not ranking["recommendations"]:
            return {"status":"STOPPED","stop_reason":"NO_FEASIBLE_APPROVED_EXPERIMENT","pending_approval_experiment_ids":pending,"remaining_budget":funds,"depth":depth,"branches":{}}
        best=ranking["recommendations"][0]
        if best["utility"] <= 0:
            return {"status":"STOPPED","stop_reason":"NON_POSITIVE_NET_UTILITY","best_available_utility":best["utility"],"remaining_budget":funds,"depth":depth,"branches":{}}
        if best["expected_information_gain_bits"] < min_expected_information_gain_bits:
            return {"status":"STOPPED","stop_reason":"MINIMUM_INFORMATION_GAIN_NOT_MET","best_available_expected_information_gain_bits":best["expected_information_gain_bits"],"remaining_budget":funds,"depth":depth,"branches":{}}
        chosen=next(c for c in approved if c.experiment_id==best["experiment_id"])
        selected.add(chosen.experiment_id)
        rest=tuple(c for c in remaining if c.experiment_id!=chosen.experiment_id)
        branches={}
        for outcome in best["outcomes"]:
            label=outcome["outcome"]
            branches[label]={"predictive_probability":outcome["predictive_probability"],
                "posterior_if_observed":outcome["posterior"],
                "next_policy":build(outcome["posterior"],rest,funds-chosen.cost,depth+1)}
        return {"status":"RECOMMENDED_NOT_EXECUTED","experiment_id":chosen.experiment_id,
            "approval_token_supplied":True,"approval_token":approval_ids[chosen.experiment_id],
            "expected_information_gain_bits":best["expected_information_gain_bits"],
            "expected_net_utility":best["utility"],"cost":chosen.cost,"risk":chosen.risk,
            "remaining_budget_after_proposed_experiment":funds-chosen.cost,"depth":depth,
            "pending_approval_experiment_ids":pending,"branches":branches}
    root=build(dict(priors),tuple(candidates),float(budget),0)
    return {"schema":SCHEMA,"policy":root,"policy_node_count":nodes,
        "selected_experiment_ids":sorted(selected),"budget":float(budget),"max_steps":max_steps,
        "min_expected_information_gain_bits":float(min_expected_information_gain_bits),
        "approval_gate":{"required":True,"approval_tokens_are_caller_supplied":True,
            "approver_identity_authenticated":False,"authorization_scope_or_expiry_verified":False},
        "execution_status":"NOT_EXECUTED","budget_spent":0.0,"measurements_validated":False,
        "scientific_truth_established":False,
        "interpretation":"Branches are conditional model predictions, not observations. A separate governed executor must re-check authorization, execute, reconcile actual cost and validate evidence."}
