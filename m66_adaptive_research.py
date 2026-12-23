"""M66: adaptive experimental research with sequential Bayesian evidence updates.

All priors, likelihoods, costs, risks, feasibility declarations and observations
are caller supplied. The engine recommends; it never executes experiments.
"""
from __future__ import annotations
from dataclasses import dataclass
import json, math, sqlite3
from pathlib import Path
from typing import Mapping

@dataclass(frozen=True)
class CandidateExperiment:
    experiment_id: str
    likelihoods: Mapping[str, Mapping[str, float]]
    cost: float = 0.0
    risk: float = 0.0
    feasible: bool = True
    rationale: str = ""

def _normalise(weights: Mapping[str,float]) -> dict[str,float]:
    if not weights or any(not math.isfinite(float(v)) or float(v)<0 for v in weights.values()):
        raise ValueError("probability weights must be finite and non-negative")
    total=sum(float(v) for v in weights.values())
    if total<=0: raise ValueError("probability weights must have positive mass")
    return {k:float(v)/total for k,v in weights.items()}

def _entropy(p: Mapping[str,float]) -> float:
    return -sum(v*math.log2(v) for v in p.values() if v>0)

def _validate(e: CandidateExperiment, hypotheses: list[str]) -> None:
    if not e.experiment_id or not math.isfinite(e.cost) or e.cost<0: raise ValueError("invalid experiment ID or cost")
    if not math.isfinite(e.risk) or not 0<=e.risk<=1: raise ValueError("risk must be in [0,1]")
    if not e.likelihoods: raise ValueError("experiment must declare outcomes")
    for outcome,row in e.likelihoods.items():
        if set(row)!=set(hypotheses): raise ValueError(f"outcome {outcome!r} must define every hypothesis")
        if any(not math.isfinite(float(v)) or not 0<=float(v)<=1 for v in row.values()): raise ValueError("likelihoods must be probabilities")
    for h in hypotheses:
        if not math.isclose(sum(float(row[h]) for row in e.likelihoods.values()),1,rel_tol=1e-9,abs_tol=1e-9):
            raise ValueError(f"likelihoods for {h!r} must sum to one")

def _eig(prior: Mapping[str,float], e: CandidateExperiment) -> float:
    expected=0.0
    for outcome,row in e.likelihoods.items():
        p_out=sum(prior[h]*float(row[h]) for h in prior)
        if p_out:
            posterior=_normalise({h:prior[h]*float(row[h]) for h in prior})
            expected += p_out*_entropy(posterior)
    return max(0.0,_entropy(prior)-expected)

class AdaptiveResearchEngine:
    """Persistent research loop: recommend -> observe -> update -> recommend."""

    def __init__(self,database: str|Path):
        self.database=str(database)
        with sqlite3.connect(self.database) as db:
            db.execute("CREATE TABLE IF NOT EXISTS m66_sessions (session_id TEXT PRIMARY KEY, prior TEXT NOT NULL, catalogue TEXT NOT NULL, budget REAL NOT NULL, cost_weight REAL NOT NULL, risk_weight REAL NOT NULL, spent REAL NOT NULL DEFAULT 0, posterior TEXT NOT NULL)")
            db.execute("CREATE TABLE IF NOT EXISTS m66_events (session_id TEXT NOT NULL, sequence INTEGER NOT NULL, event_type TEXT NOT NULL, payload TEXT NOT NULL, PRIMARY KEY(session_id,sequence))")
            db.execute("CREATE TABLE IF NOT EXISTS m66_plans (session_id TEXT NOT NULL, experiment_id TEXT NOT NULL, status TEXT NOT NULL, PRIMARY KEY(session_id,experiment_id))")

    def start(self,session_id:str,priors:Mapping[str,float],experiments:list[CandidateExperiment],budget:float,cost_weight:float=0.0,risk_weight:float=0.0)->dict:
        if not session_id or not math.isfinite(budget) or budget<0: raise ValueError("session ID and non-negative finite budget required")
        if not math.isfinite(cost_weight) or cost_weight<0 or not math.isfinite(risk_weight) or risk_weight<0: raise ValueError("penalty weights must be finite and non-negative")
        prior=_normalise(priors)
        if len(prior)<2: raise ValueError("at least two hypotheses required")
        ids=[e.experiment_id for e in experiments]
        if len(ids)!=len(set(ids)): raise ValueError("experiment IDs must be unique")
        for e in experiments: _validate(e,list(prior))
        catalogue={e.experiment_id:{"likelihoods":e.likelihoods,"cost":e.cost,"risk":e.risk,"feasible":e.feasible,"rationale":e.rationale} for e in experiments}
        with sqlite3.connect(self.database) as db:
            if db.execute("SELECT 1 FROM m66_sessions WHERE session_id=?",(session_id,)).fetchone(): raise ValueError("session already exists")
            db.execute("INSERT INTO m66_sessions(session_id,prior,catalogue,budget,cost_weight,risk_weight,spent,posterior) VALUES(?,?,?,?,?,?,0,?)",
                       (session_id,json.dumps(prior,sort_keys=True),json.dumps(catalogue,sort_keys=True),budget,cost_weight,risk_weight,json.dumps(prior,sort_keys=True)))
            self._event(db,session_id,"SESSION_STARTED",{"prior":prior,"budget":budget,"candidate_count":len(experiments)})
        return self.state(session_id)

    @staticmethod
    def _event(db,session_id,event_type,payload):
        seq=db.execute("SELECT COALESCE(MAX(sequence),0)+1 FROM m66_events WHERE session_id=?",(session_id,)).fetchone()[0]
        db.execute("INSERT INTO m66_events VALUES(?,?,?,?)",(session_id,seq,event_type,json.dumps(payload,sort_keys=True,allow_nan=False)))

    def recommend(self,session_id:str)->dict:
        with sqlite3.connect(self.database) as db:
            row=db.execute("SELECT catalogue,budget,cost_weight,risk_weight,spent,posterior FROM m66_sessions WHERE session_id=?",(session_id,)).fetchone()
            if row is None: raise KeyError(session_id)
            catalogue,budget,cw,rw,spent,posterior_json=row
            posterior=json.loads(posterior_json)
            completed={r[0] for r in db.execute("SELECT experiment_id FROM m66_plans WHERE session_id=? AND status='OBSERVED'",(session_id,))}
            planned={r[0] for r in db.execute("SELECT experiment_id FROM m66_plans WHERE session_id=?",(session_id,))}
            options=[]
            for eid,spec in json.loads(catalogue).items():
                if eid in planned or not spec["feasible"] or spent+spec["cost"]>budget+1e-12: continue
                exp=CandidateExperiment(eid,spec["likelihoods"],spec["cost"],spec["risk"],spec["feasible"],spec["rationale"])
                gain=_eig(posterior,exp); utility=gain-cw*exp.cost-rw*exp.risk
                options.append((utility,gain,eid,spec))
            if not options:
                result={"status":"NO_REMAINING_POSITIVE_UTILITY_EXPERIMENT","posterior":posterior,"remaining_budget":budget-spent,"recommendation":None}
            else:
                utility,gain,eid,spec=max(options,key=lambda x:(x[0],x[1],x[2]))
                if utility<=0:
                    result={"status":"NO_REMAINING_POSITIVE_UTILITY_EXPERIMENT","posterior":posterior,"remaining_budget":budget-spent,"recommendation":None}
                else:
                    db.execute("INSERT INTO m66_plans VALUES(?,?,?)",(session_id,eid,"PLANNED"))
                    result={"status":"EXPERIMENT_RECOMMENDED","posterior":posterior,"remaining_budget":budget-spent,"recommendation":{"experiment_id":eid,"expected_information_gain_bits":gain,"utility":utility,"cost":spec["cost"],"risk":spec["risk"],"rationale":spec["rationale"]}}
            self._event(db,session_id,"RECOMMENDATION",result)
            return result

    def observe(self,session_id:str,experiment_id:str,outcome:str,observation_provenance:str|None=None)->dict:
        with sqlite3.connect(self.database) as db:
            row=db.execute("SELECT posterior,catalogue,spent,budget FROM m66_sessions WHERE session_id=?",(session_id,)).fetchone()
            if row is None: raise KeyError(session_id)
            posterior_json,catalogue_json,spent,budget=row
            plan=db.execute("SELECT status FROM m66_plans WHERE session_id=? AND experiment_id=?",(session_id,experiment_id)).fetchone()
            if plan is None or plan[0]!="PLANNED": raise ValueError("experiment must be recommended and not previously observed")
            spec=json.loads(catalogue_json)[experiment_id]
            exp=CandidateExperiment(experiment_id,spec["likelihoods"],spec["cost"],spec["risk"],spec["feasible"],spec["rationale"])
            hypotheses=list(json.loads(posterior_json))
            if outcome not in exp.likelihoods: raise ValueError("outcome not declared by experiment likelihood model")
            current=json.loads(posterior_json)
            weights={h:current[h]*float(exp.likelihoods[outcome][h]) for h in hypotheses}
            if sum(weights.values())<=0: raise ValueError("observed outcome has zero probability under current model")
            updated=_normalise(weights)
            db.execute("UPDATE m66_sessions SET posterior=?,spent=? WHERE session_id=?",(json.dumps(updated,sort_keys=True),spent+exp.cost,session_id))
            db.execute("UPDATE m66_plans SET status='OBSERVED' WHERE session_id=? AND experiment_id=?",(session_id,experiment_id))
            payload={"experiment_id":experiment_id,"outcome":outcome,"posterior_before":current,"posterior_after":updated,"cost":exp.cost,"observation_provenance":observation_provenance,"interpretation":"Model-conditional Bayesian update; provenance is a caller-supplied reference, not authenticated."}
            self._event(db,session_id,"OBSERVATION_RECORDED",payload)
            return payload

    def state(self,session_id:str)->dict:
        with sqlite3.connect(self.database) as db:
            row=db.execute("SELECT prior,posterior,budget,spent FROM m66_sessions WHERE session_id=?",(session_id,)).fetchone()
            if row is None: raise KeyError(session_id)
            events=db.execute("SELECT COUNT(*) FROM m66_events WHERE session_id=?",(session_id,)).fetchone()[0]
            plans=db.execute("SELECT experiment_id,status FROM m66_plans WHERE session_id=? ORDER BY experiment_id",(session_id,)).fetchall()
        prior,posterior,budget,spent=row
        return {"session_id":session_id,"prior":json.loads(prior),"posterior":json.loads(posterior),"prior_entropy_bits":_entropy(json.loads(prior)),"current_entropy_bits":_entropy(json.loads(posterior)),"budget":budget,"spent":spent,"remaining_budget":budget-spent,"experiments": [{"experiment_id":x,"status":s} for x,s in plans],"event_count":events}

    def history(self,session_id:str)->list[dict]:
        with sqlite3.connect(self.database) as db:
            rows=db.execute("SELECT sequence,event_type,payload FROM m66_events WHERE session_id=? ORDER BY sequence",(session_id,)).fetchall()
        return [{"sequence":n,"event_type":t,"payload":json.loads(p)} for n,t,p in rows]
