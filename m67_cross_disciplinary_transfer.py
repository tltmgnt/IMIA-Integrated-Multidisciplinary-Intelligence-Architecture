"""M67: auditable cross-disciplinary pattern transfer and receiving-domain validation.

Similarity produces candidate transfers, never accepted discoveries. Target-domain
observations must be supplied separately before a transfer can be assessed.
"""
from __future__ import annotations
from dataclasses import dataclass
import json, math, sqlite3
from pathlib import Path
from typing import Mapping, Sequence

@dataclass(frozen=True)
class Finding:
    finding_id: str
    domain: str
    pattern_id: str
    features: Mapping[str, float]
    mechanism: str
    boundary_conditions: tuple[str, ...]
    evidence_status: str
    provenance_ids: tuple[str, ...] = ()

@dataclass(frozen=True)
class TransferCandidate:
    candidate_id: str
    source_finding_id: str
    target_domain: str
    feature_mapping: Mapping[str, str]
    hypothesis_statement: str
    predictions: Mapping[str, float]
    target_conditions: tuple[str, ...]
    incompatibilities: tuple[str, ...] = ()

@dataclass(frozen=True)
class TargetObservation:
    condition: str
    predicted: float
    observed: float
    provenance_id: str

def _cosine(a: Mapping[str,float], b: Mapping[str,float]) -> float:
    keys=set(a)&set(b)
    if not keys: return 0.0
    dot=sum(float(a[k])*float(b[k]) for k in keys)
    na=math.sqrt(sum(float(a[k])**2 for k in keys))
    nb=math.sqrt(sum(float(b[k])**2 for k in keys))
    if na==0 or nb==0: return 0.0
    return max(0.0,min(1.0,dot/(na*nb)))

def _finite_map(values: Mapping[str,float], label:str)->None:
    if not values or any(not math.isfinite(float(v)) for v in values.values()):
        raise ValueError(f"{label} must contain finite numeric values")

class CrossDisciplinaryTransferEngine:
    def __init__(self,database:str|Path):
        self.database=str(database)
        with sqlite3.connect(self.database) as db:
            db.execute("CREATE TABLE IF NOT EXISTS m67_findings (finding_id TEXT PRIMARY KEY,payload TEXT NOT NULL)")
            db.execute("CREATE TABLE IF NOT EXISTS m67_candidates (candidate_id TEXT PRIMARY KEY,payload TEXT NOT NULL,status TEXT NOT NULL)")
            db.execute("CREATE TABLE IF NOT EXISTS m67_assessments (candidate_id TEXT PRIMARY KEY,payload TEXT NOT NULL)")
            db.execute("CREATE TABLE IF NOT EXISTS m67_events (seq INTEGER PRIMARY KEY AUTOINCREMENT,event_type TEXT NOT NULL,entity_id TEXT NOT NULL,payload TEXT NOT NULL)")

    def _event(self,db,event_type,entity_id,payload):
        db.execute("INSERT INTO m67_events(event_type,entity_id,payload) VALUES(?,?,?)",(event_type,entity_id,json.dumps(payload,sort_keys=True,allow_nan=False)))

    def register_finding(self,finding:Finding)->dict:
        if not finding.finding_id or not finding.domain or not finding.pattern_id or not finding.mechanism:
            raise ValueError("finding ID, domain, pattern, and mechanism are required")
        _finite_map(finding.features,"features")
        if finding.evidence_status not in {"SUPPORTED","CANDIDATE","REPRODUCED","UNVERIFIED"}:
            raise ValueError("unsupported evidence status label")
        payload={"finding_id":finding.finding_id,"domain":finding.domain,"pattern_id":finding.pattern_id,"features":dict(finding.features),"mechanism":finding.mechanism,"boundary_conditions":list(finding.boundary_conditions),"evidence_status":finding.evidence_status,"provenance_ids":list(finding.provenance_ids)}
        with sqlite3.connect(self.database) as db:
            db.execute("INSERT INTO m67_findings VALUES(?,?)",(finding.finding_id,json.dumps(payload,sort_keys=True)))
            self._event(db,"FINDING_REGISTERED",finding.finding_id,payload)
        return payload

    def propose(self,candidate:TransferCandidate,receiving_features:Mapping[str,float],minimum_similarity:float=0.0)->dict:
        if not candidate.candidate_id or not candidate.target_domain or not candidate.hypothesis_statement:
            raise ValueError("candidate ID, target domain, and hypothesis statement required")
        _finite_map(receiving_features,"receiving features")
        if not 0<=minimum_similarity<=1: raise ValueError("minimum similarity must be in [0,1]")
        with sqlite3.connect(self.database) as db:
            row=db.execute("SELECT payload FROM m67_findings WHERE finding_id=?",(candidate.source_finding_id,)).fetchone()
            if row is None: raise KeyError(candidate.source_finding_id)
            source=json.loads(row[0])
            if source["domain"]==candidate.target_domain: raise ValueError("source and target domains must differ")
            if db.execute("SELECT 1 FROM m67_candidates WHERE candidate_id=?",(candidate.candidate_id,)).fetchone(): raise ValueError("candidate ID already exists")
            if not candidate.feature_mapping or any(s not in source["features"] or t not in receiving_features for s,t in candidate.feature_mapping.items()):
                raise ValueError("feature mapping must reference existing source and receiving features")
            if not candidate.predictions or any(not math.isfinite(float(v)) for v in candidate.predictions.values()):
                raise ValueError("candidate predictions must be finite and non-empty")
            if set(candidate.predictions)!=set(candidate.target_conditions):
                raise ValueError("each target condition must have exactly one prediction")
            mapped_source={t:source["features"][s] for s,t in candidate.feature_mapping.items()}
            mapped_target={t:receiving_features[t] for t in candidate.feature_mapping.values()}
            similarity=_cosine(mapped_source,mapped_target)
            coverage=len(set(candidate.feature_mapping.values()))/len(receiving_features)
            penalty=min(1.0,0.25*len(candidate.incompatibilities))
            score=max(0.0,similarity*coverage*(1-penalty))
            status="REVIEWABLE_CANDIDATE" if score>=minimum_similarity and not candidate.incompatibilities else "LOW_COMPATIBILITY_OR_CONFLICT"
            payload={"candidate_id":candidate.candidate_id,"source_finding":source,"target_domain":candidate.target_domain,"feature_mapping":dict(candidate.feature_mapping),"hypothesis_statement":candidate.hypothesis_statement,"predictions":dict(candidate.predictions),"target_conditions":list(candidate.target_conditions),"incompatibilities":list(candidate.incompatibilities),"structural_similarity":similarity,"mapping_coverage":coverage,"compatibility_score":score,"status":status,"limitations":["feature mapping and receiving-domain feature values are caller supplied","cosine similarity is descriptive, not mechanistic proof","source evidence status does not transfer to the receiving domain"]}
            db.execute("INSERT INTO m67_candidates VALUES(?,?,?)",(candidate.candidate_id,json.dumps(payload,sort_keys=True),"PROPOSED"))
            self._event(db,"TRANSFER_PROPOSED",candidate.candidate_id,payload)
            return payload

    def validate(self,candidate_id:str,observations:Sequence[TargetObservation],absolute_error_tolerance:float,minimum_observations:int=2)->dict:
        if not math.isfinite(absolute_error_tolerance) or absolute_error_tolerance<0 or minimum_observations<1:
            raise ValueError("invalid validation threshold or minimum observation count")
        with sqlite3.connect(self.database) as db:
            row=db.execute("SELECT payload,status FROM m67_candidates WHERE candidate_id=?",(candidate_id,)).fetchone()
            if row is None: raise KeyError(candidate_id)
            candidate,status=row
            if status=="VALIDATED_CANDIDATE": raise ValueError("candidate already assessed; create a new version for reassessment")
            data=json.loads(candidate)
            seen=set(); records=[]
            for obs in observations:
                if obs.condition not in data["predictions"]: raise ValueError(f"unexpected target condition {obs.condition!r}")
                if obs.condition in seen: raise ValueError("duplicate target condition")
                if not obs.provenance_id: raise ValueError("each observation requires a provenance reference")
                if not math.isfinite(obs.predicted) or not math.isfinite(obs.observed): raise ValueError("observations must be finite")
                expected=float(data["predictions"][obs.condition])
                if not math.isclose(obs.predicted,expected,rel_tol=1e-9,abs_tol=1e-9):
                    raise ValueError("observation prediction does not match registered candidate prediction")
                seen.add(obs.condition)
                records.append({"condition":obs.condition,"predicted":expected,"observed":obs.observed,"absolute_error":abs(expected-obs.observed),"provenance_id":obs.provenance_id})
            if len(records)<minimum_observations:
                result={"status":"INCONCLUSIVE","reason":"insufficient target-domain observations","n":len(records)}
            else:
                errors=[r["absolute_error"] for r in records]
                result={"status":"SUPPORTED_IN_TESTED_CONDITIONS" if all(e<=absolute_error_tolerance for e in errors) else "CONTRADICTED_IN_TESTED_CONDITIONS","mean_absolute_error":sum(errors)/len(errors),"max_absolute_error":max(errors),"n":len(records)}
            result.update({"candidate_id":candidate_id,"target_domain":data["target_domain"],"absolute_error_tolerance":absolute_error_tolerance,"minimum_observations":minimum_observations,"observations":records,"interpretation":"Receiving-domain assessment only; results do not establish universal transfer, mechanism, or scientific truth."})
            db.execute("INSERT OR REPLACE INTO m67_assessments VALUES(?,?)",(candidate_id,json.dumps(result,sort_keys=True)))
            db.execute("UPDATE m67_candidates SET status=? WHERE candidate_id=?",(result["status"],candidate_id))
            self._event(db,"TARGET_DOMAIN_ASSESSMENT",candidate_id,result)
            return result

    def history(self)->list[dict]:
        with sqlite3.connect(self.database) as db:
            rows=db.execute("SELECT seq,event_type,entity_id,payload FROM m67_events ORDER BY seq").fetchall()
        return [{"sequence":s,"event_type":t,"entity_id":i,"payload":json.loads(p)} for s,t,i,p in rows]
