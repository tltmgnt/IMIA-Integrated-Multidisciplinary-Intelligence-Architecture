"""M65: transparent, model-conditional experiment design by expected information gain."""
from __future__ import annotations
from dataclasses import dataclass
from itertools import product
import json, math, sqlite3
from pathlib import Path
from typing import Mapping, Sequence

@dataclass(frozen=True)
class Experiment:
    experiment_id: str
    likelihoods: Mapping[str, Mapping[str, float]]
    cost: float = 0.0
    risk: float = 0.0
    feasible: bool = True
    rationale: str = ""

def _normalise(values: Mapping[str, float], label: str) -> dict[str, float]:
    if not values or any(not math.isfinite(float(v)) or float(v) < 0 for v in values.values()):
        raise ValueError(f"{label} must contain finite non-negative weights")
    total = sum(float(v) for v in values.values())
    if total <= 0: raise ValueError(f"{label} must have positive total weight")
    return {k: float(v)/total for k,v in values.items()}

def _entropy(p: Mapping[str,float]) -> float:
    return -sum(v*math.log2(v) for v in p.values() if v > 0)

def _validate_experiment(exp: Experiment, hypotheses: Sequence[str]) -> None:
    if not exp.experiment_id or not math.isfinite(exp.cost) or exp.cost < 0:
        raise ValueError("experiment ID and finite non-negative cost are required")
    if not math.isfinite(exp.risk) or not 0 <= exp.risk <= 1:
        raise ValueError("risk must be between zero and one")
    if not exp.likelihoods: raise ValueError("experiment needs possible outcomes")
    for outcome, row in exp.likelihoods.items():
        if set(row) != set(hypotheses): raise ValueError(f"outcome {outcome!r} must specify every hypothesis")
        if any(not math.isfinite(float(v)) or not 0 <= float(v) <= 1 for v in row.values()):
            raise ValueError("likelihoods must be finite probabilities")
    for h in hypotheses:
        if not math.isclose(sum(float(row[h]) for row in exp.likelihoods.values()),1.0,rel_tol=1e-9,abs_tol=1e-9):
            raise ValueError(f"outcome likelihoods for {h!r} must sum to one")

def _joint_information_gain(prior: Mapping[str,float], experiments: Sequence[Experiment]) -> float:
    if not experiments: return 0.0
    names=[list(e.likelihoods) for e in experiments]
    if math.prod(len(x) for x in names)>4096: raise ValueError("joint outcome space exceeds 4096; split the design set")
    expected=0.0
    for combo in product(*names):
        weights={h:prior[h]*math.prod(float(e.likelihoods[o][h]) for e,o in zip(experiments,combo)) for h in prior}
        p=sum(weights.values())
        if p>0: expected += p*_entropy({h:w/p for h,w in weights.items()})
    return max(0.0,_entropy(prior)-expected)

class ExperimentDesignEngine:
    """Greedy budget-constrained design; inputs and assumptions remain explicit."""
    def __init__(self,database: str|Path):
        self.database=str(database)
        with sqlite3.connect(self.database) as db:
            db.execute("CREATE TABLE IF NOT EXISTS m65_designs (design_id TEXT PRIMARY KEY,payload TEXT NOT NULL)")
            db.execute("CREATE TABLE IF NOT EXISTS m65_observations (design_id TEXT NOT NULL,experiment_id TEXT NOT NULL,outcome TEXT NOT NULL,posterior TEXT NOT NULL,PRIMARY KEY(design_id,experiment_id))")

    def design(self,design_id:str,priors:Mapping[str,float],experiments:Sequence[Experiment],budget:float,cost_weight:float=0.0,risk_weight:float=0.0,minimum_information_gain:float=0.0)->dict:
        if not design_id or not math.isfinite(budget) or budget<0: raise ValueError("design_id and finite non-negative budget required")
        if min(cost_weight,risk_weight,minimum_information_gain)<0: raise ValueError("weights and threshold must be non-negative")
        prior=_normalise(priors,"priors")
        if len(prior)<2: raise ValueError("at least two competing hypotheses required")
        ids=[e.experiment_id for e in experiments]
        if len(ids)!=len(set(ids)): raise ValueError("experiment IDs must be unique")
        for e in experiments: _validate_experiment(e,list(prior))
        remaining=[e for e in experiments if e.feasible and e.cost<=budget]
        selected=[]; steps=[]; spent=0.0
        while remaining:
            options=[]
            before=_joint_information_gain(prior,selected)
            for e in remaining:
                if spent+e.cost>budget+1e-12: continue
                marginal=max(0.0,_joint_information_gain(prior,selected+[e])-before)
                utility=marginal-cost_weight*e.cost-risk_weight*e.risk
                options.append((utility,marginal,e))
            if not options: break
            utility,marginal,best=max(options,key=lambda x:(x[0],x[1],x[2].experiment_id))
            if marginal<minimum_information_gain or utility<=0: break
            selected.append(best); remaining.remove(best); spent+=best.cost
            steps.append({"experiment_id":best.experiment_id,"marginal_information_gain_bits":marginal,"utility":utility,"cost":best.cost,"risk":best.risk,"rationale":best.rationale})
        gain=_joint_information_gain(prior,selected); entropy=_entropy(prior)
        result={"design_id":design_id,"status":"DESIGNED" if selected else "NO_FEASIBLE_POSITIVE_UTILITY_DESIGN","prior":prior,"selected_experiments":steps,"expected_information_gain_bits":gain,"prior_entropy_bits":entropy,"expected_remaining_entropy_bits":max(0.0,entropy-gain),"budget":budget,"estimated_cost":spent,"assumptions":["priors and likelihoods are caller-supplied","candidate outcomes are conditionally independent given each hypothesis","information gain is model-conditional, not evidence that a hypothesis is true"]}
        with sqlite3.connect(self.database) as db: db.execute("INSERT OR REPLACE INTO m65_designs VALUES (?,?)",(design_id,json.dumps(result,sort_keys=True,allow_nan=False)))
        return result

    def update(self,design_id:str,experiment:Experiment,observed_outcome:str)->dict:
        with sqlite3.connect(self.database) as db: row=db.execute("SELECT payload FROM m65_designs WHERE design_id=?",(design_id,)).fetchone()
        if row is None: raise KeyError(design_id)
        result=json.loads(row[0])
        if experiment.experiment_id not in {x["experiment_id"] for x in result["selected_experiments"]}: raise ValueError("only selected experiments can be updated")
        hypotheses=list(result["prior"]); _validate_experiment(experiment,hypotheses)
        if observed_outcome not in experiment.likelihoods: raise ValueError("observed outcome absent from likelihood model")
        weights={h:result["prior"][h]*float(experiment.likelihoods[observed_outcome][h]) for h in hypotheses}
        posterior=_normalise(weights,"posterior")
        with sqlite3.connect(self.database) as db:
            db.execute("INSERT OR REPLACE INTO m65_observations VALUES (?,?,?,?)",(design_id,experiment.experiment_id,observed_outcome,json.dumps(posterior,sort_keys=True)))
        return {"design_id":design_id,"experiment_id":experiment.experiment_id,"observed_outcome":observed_outcome,"posterior":posterior,"interpretation":"Bayesian update conditional on supplied prior and likelihood model; not proof."}

    def history(self)->list[dict]:
        with sqlite3.connect(self.database) as db: rows=db.execute("SELECT payload FROM m65_designs ORDER BY design_id").fetchall()
        return [json.loads(r[0]) for r in rows]
