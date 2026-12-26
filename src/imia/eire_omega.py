"""EIRE-Ω event classification, resilience, and governance primitives."""
from __future__ import annotations
import hashlib, json, math, sqlite3
from contextlib import contextmanager
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Any, Iterable, Mapping, Sequence

SCHEMA = "imia.eire.event.v1"
REGISTRY_SCHEMA = "imia.eire.registry.v1"

class Severity(int, Enum):
    INFO=0; MINOR=1; RECOVERABLE=2; SIGNIFICANT=3; CRITICAL=4; SYSTEMIC=5

class EventState(str, Enum):
    DETECTED="DETECTED"; CLASSIFIED="CLASSIFIED"; CONTAINED="CONTAINED"
    INVESTIGATING="INVESTIGATING"; RECOVERING="RECOVERING"; VERIFYING="VERIFYING"
    CLOSED="CLOSED"; REJECTED="REJECTED"

_ALLOWED = {
 EventState.DETECTED:{EventState.CLASSIFIED,EventState.CONTAINED,EventState.REJECTED},
 EventState.CLASSIFIED:{EventState.CONTAINED,EventState.INVESTIGATING,EventState.REJECTED},
 EventState.CONTAINED:{EventState.INVESTIGATING,EventState.RECOVERING},
 EventState.INVESTIGATING:{EventState.RECOVERING,EventState.REJECTED,EventState.CONTAINED},
 EventState.RECOVERING:{EventState.VERIFYING,EventState.CONTAINED},
 EventState.VERIFYING:{EventState.CLOSED,EventState.RECOVERING,EventState.CONTAINED},
 EventState.CLOSED:set(), EventState.REJECTED:set(),
}
def _now():
    return datetime.now(timezone.utc).isoformat()
def _unit(v,name):
    if isinstance(v,bool) or not isinstance(v,(int,float)): raise TypeError(f"{name} must be numeric")
    v=float(v)
    if not math.isfinite(v) or not 0 <= v <= 1: raise ValueError(f"{name} must be finite and in [0,1]")
    return v

@dataclass(frozen=True)
class Event:
    event_id:str
    event_type:str
    severity:Severity
    source_id:str
    scope:tuple[str,...]
    occurred_at:str=field(default_factory=_now)
    state:EventState=EventState.DETECTED
    evidence_refs:tuple[str,...]=()
    probability:float|None=None
    probability_interval:tuple[float,float]|None=None
    impact:int=1
    exposure:int=1
    model_id:str|None=None
    shared_dependency_ids:tuple[str,...]=()
    assumption_ids:tuple[str,...]=()
    deadline_at:str|None=None
    idempotency_key:str|None=None
    metadata:Mapping[str,Any]=field(default_factory=dict)

    def __post_init__(self):
        for n in ("event_id","event_type","source_id"):
            if not getattr(self,n).strip(): raise ValueError(f"{n} must be non-empty")
        if not isinstance(self.severity,Severity): object.__setattr__(self,"severity",Severity(self.severity))
        if not isinstance(self.state,EventState): object.__setattr__(self,"state",EventState(self.state))
        critical=(self.severity>=Severity.CRITICAL or bool(self.metadata.get("integrity_compromised"))
                  or bool(self.metadata.get("unauthorized_action")))
        if critical and self.state in {EventState.CLASSIFIED,EventState.REJECTED}:
            raise ValueError("critical or integrity-compromised events must be contained before classification or rejection")
        if critical and self.state != EventState.DETECTED:
            refs=self.metadata.get("containment_evidence_refs",())
            if not isinstance(refs,(list,tuple)) or not refs or any(not isinstance(x,str) or not x.strip() for x in refs):
                raise ValueError("critical event states after detection require containment evidence references")
        if not self.scope or any(not x.strip() for x in self.scope): raise ValueError("scope must be non-empty")
        if not 1<=self.impact<=5 or not 1<=self.exposure<=5: raise ValueError("impact/exposure must be 1..5")
        if self.probability is not None: _unit(self.probability,"probability")
        if self.probability_interval is not None:
            if len(self.probability_interval)!=2: raise ValueError("probability interval needs two bounds")
            lo=_unit(self.probability_interval[0],"lower bound"); hi=_unit(self.probability_interval[1],"upper bound")
            if lo>hi: raise ValueError("probability interval is reversed")
            if self.probability is not None and not lo<=self.probability<=hi: raise ValueError("probability outside interval")

    def to_dict(self):
        d=asdict(self); d["severity"]=int(self.severity); d["state"]=self.state.value
        for k in ("scope","evidence_refs","shared_dependency_ids","assumption_ids"): d[k]=list(getattr(self,k))
        d["probability_interval"]=list(self.probability_interval) if self.probability_interval is not None else None
        d["schema"]=SCHEMA
        containment_refs=self.metadata.get("containment_evidence_refs")
        if containment_refs is not None:
            d["containment_evidence_refs"]=list(containment_refs)
        return d

def assess_risk(event:Event):
    if event.probability is None:
        return {"status":"UNQUANTIFIED","expected_risk":None,"lower_bound":None,"upper_bound":None,
                "note":"No probability supplied; no default rate is invented."}
    factor=event.impact*event.exposure
    lo,hi=event.probability_interval or (event.probability,event.probability)
    return {"status":"ESTIMATED","expected_risk":event.probability*factor,
            "lower_bound":lo*factor,"upper_bound":hi*factor,"impact":event.impact,
            "exposure":event.exposure,"scale":"heuristic probability × impact × exposure; not calibrated loss"}

def affected_components(dependencies:Mapping[str,Sequence[str]],roots:Iterable[str]):
    seen=set(roots); todo=list(seen)
    while todo:
        for child in dependencies.get(todo.pop(),()):
            if child not in seen: seen.add(child); todo.append(child)
    return sorted(seen)

def classify_response(event:Event):
    critical=(event.severity>=Severity.CRITICAL or bool(event.metadata.get("integrity_compromised"))
              or bool(event.metadata.get("unauthorized_action")))
    if critical: action="CONTAIN_AND_ESCALATE"
    elif event.severity==Severity.SIGNIFICANT: action="SUSPEND_SCOPE_AND_INVESTIGATE"
    elif event.severity==Severity.RECOVERABLE: action="RETRY_OR_ALTERNATE_WITH_IDEMPOTENCY"
    elif event.severity==Severity.MINOR: action="REPAIR_AND_VERIFY"
    else: action="RECORD_AND_CONTINUE"
    return {"action":action,"human_approval_required":critical,"affected_scope":list(event.scope),
            "automatic_claim_promotion":False}

def transition_event(event:Event,new_state:EventState,verification_refs:Sequence[str]=(),containment_refs:Sequence[str]=()):
    if not isinstance(new_state,EventState): new_state=EventState(new_state)
    critical=(event.severity>=Severity.CRITICAL or bool(event.metadata.get("integrity_compromised")) or bool(event.metadata.get("unauthorized_action")))
    if event.state==EventState.DETECTED and critical and new_state!=EventState.CONTAINED:
        raise ValueError("critical or integrity-compromised events must be contained before classification or rejection")
    if new_state not in _ALLOWED[event.state]: raise ValueError(f"invalid transition {event.state.value}->{new_state.value}")
    if new_state==EventState.CLOSED and not verification_refs: raise ValueError("closure requires verification evidence")
    meta=dict(event.metadata)
    if critical and event.state==EventState.DETECTED and new_state==EventState.CONTAINED:
        refs=[x for x in containment_refs if isinstance(x,str) and x.strip()]
        if not refs: raise ValueError("critical containment requires evidence references")
        meta["containment_evidence_refs"]=refs
    if verification_refs: meta["verification_refs"]=list(verification_refs)
    return Event(**{**event.__dict__,"state":new_state,"metadata":meta})

def _tokens(e):
    out=set(e.shared_dependency_ids)|set(e.assumption_ids)
    if e.model_id: out.add("model:"+e.model_id)
    if e.source_id: out.add("source:"+e.source_id)
    return out

def detect_correlated_failures(events:Sequence[Event],threshold:float=0.5):
    threshold=_unit(threshold,"threshold"); findings=[]
    for i,a in enumerate(events):
        for b in events[i+1:]:
            x,y=_tokens(a),_tokens(b); overlap=x&y; union=x|y
            score=len(overlap)/len(union) if union else 0.0
            declared_a=bool(a.model_id or a.shared_dependency_ids or a.assumption_ids)
            declared_b=bool(b.model_id or b.shared_dependency_ids or b.assumption_ids)
            if a.source_id==b.source_id or (a.model_id and a.model_id==b.model_id) or (overlap and score>=threshold):
                status="CORRELATED_OR_COMMON_CAUSE_RISK"
            elif not declared_a or not declared_b: status="INDEPENDENCE_NOT_ESTABLISHED"
            else: status="NO_SHARED_DECLARED_DEPENDENCY_DETECTED"
            findings.append({"left_event_id":a.event_id,"right_event_id":b.event_id,
                "shared_tokens":sorted(overlap),"jaccard_similarity":score,"status":status,
                "warning":"Metadata overlap is a screening signal, not a statistical dependence estimate."})
    return findings

def temporal_status(now:str,deadline:str|None):
    if deadline is None: return "NO_DEADLINE"
    n=datetime.fromisoformat(now.replace("Z","+00:00")); d=datetime.fromisoformat(deadline.replace("Z","+00:00"))
    if n.tzinfo is None or d.tzinfo is None: raise ValueError("timestamps require timezone offsets")
    return "OVERDUE" if n>d else "WITHIN_WINDOW"

@dataclass(frozen=True)
class RecoveryPlan:
    idempotency_key:str
    checkpoint_ref:str
    replay_from_sequence:int
    deterministic:bool
    checkpoint_digest:str|None=None
    external_effects_reconciled:bool=False
    requires_human_approval:bool=False
    def validate(self):
        if not self.idempotency_key.strip() or not self.checkpoint_ref.strip(): raise ValueError("idempotency key and checkpoint required")
        if self.replay_from_sequence<0: raise ValueError("replay sequence cannot be negative")
        if self.checkpoint_digest is None or len(self.checkpoint_digest)!=64 or any(ch not in "0123456789abcdef" for ch in self.checkpoint_digest.lower()): raise ValueError("recovery requires a SHA-256 checkpoint digest")
        if not self.deterministic: raise ValueError("automatic replay requires deterministic replay evidence")
        if not self.external_effects_reconciled: raise ValueError("external effects must be reconciled before replay")

class SQLiteEventStore:
    """Append-only local SQLite journal; not distributed consensus."""
    def __init__(self,path:str|Path):
        self.path=str(path)
        with self._connect() as db:
            db.execute("PRAGMA journal_mode=WAL")
            db.execute("""CREATE TABLE IF NOT EXISTS event_journal(
                sequence INTEGER PRIMARY KEY AUTOINCREMENT,event_id TEXT NOT NULL,
                idempotency_key TEXT UNIQUE,payload TEXT NOT NULL,recorded_at TEXT NOT NULL)""")
            db.execute("""CREATE TABLE IF NOT EXISTS checkpoints(
                checkpoint_ref TEXT PRIMARY KEY,digest TEXT NOT NULL,payload TEXT NOT NULL,
                event_sequence INTEGER NOT NULL,recorded_at TEXT NOT NULL)""")
    @contextmanager
    def _connect(self):
        db=sqlite3.connect(self.path,timeout=10)
        try:
            db.execute("PRAGMA foreign_keys=ON")
            yield db
            db.commit()
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()
    def append(self,event:Event):
        payload=json.dumps(event.to_dict(),sort_keys=True,separators=(",",":"),allow_nan=False)
        try:
            with self._connect() as db:
                db.execute("INSERT INTO event_journal(event_id,idempotency_key,payload,recorded_at) VALUES(?,?,?,?)",
                           (event.event_id,event.idempotency_key,payload,_now()))
            return True
        except sqlite3.IntegrityError:
            if event.idempotency_key is None:
                raise
            # A retry is idempotent only when the key maps to the exact same
            # canonical payload. Reusing a key for different content is a
            # conflict, not a duplicate that may be silently discarded.
            with self._connect() as db:
                row=db.execute(
                    "SELECT payload FROM event_journal WHERE idempotency_key=?",
                    (event.idempotency_key,),
                ).fetchone()
            if row is not None and row[0] == payload:
                return False
            raise ValueError("idempotency key reused with conflicting event payload")
    def replay(self,from_sequence:int=0):
        with self._connect() as db:
            rows=db.execute("SELECT sequence,payload FROM event_journal WHERE sequence>? ORDER BY sequence",(from_sequence,)).fetchall()
        return [{"sequence":s,"event":json.loads(p)} for s,p in rows]
    def head_sequence(self):
        with self._connect() as db: return int(db.execute("SELECT COALESCE(MAX(sequence),0) FROM event_journal").fetchone()[0])
    def save_checkpoint(self,checkpoint_ref:str,state:Mapping[str,Any]):
        if not checkpoint_ref.strip(): raise ValueError("checkpoint_ref must be non-empty")
        payload=json.dumps(state,sort_keys=True,separators=(",",":"),allow_nan=False)
        digest=hashlib.sha256(payload.encode()).hexdigest()
        with self._connect() as db:
            sequence=int(db.execute("SELECT COALESCE(MAX(sequence),0) FROM event_journal").fetchone()[0])
            db.execute("INSERT INTO checkpoints(checkpoint_ref,digest,payload,event_sequence,recorded_at) VALUES(?,?,?,?,?)",
                       (checkpoint_ref,digest,payload,sequence,_now()))
        return {"checkpoint_ref":checkpoint_ref,"digest":digest,"event_sequence":sequence}
    def load_checkpoint(self,checkpoint_ref:str,expected_digest:str):
        with self._connect() as db:
            row=db.execute("SELECT digest,payload,event_sequence FROM checkpoints WHERE checkpoint_ref=?",(checkpoint_ref,)).fetchone()
        if row is None: raise KeyError(checkpoint_ref)
        digest,payload,sequence=row
        actual=hashlib.sha256(payload.encode()).hexdigest()
        if digest!=actual or expected_digest!=actual: raise ValueError("checkpoint integrity verification failed")
        return {"state":json.loads(payload),"digest":digest,"event_sequence":sequence}

def authorize_claim_promotion(*,evidence_verified:bool,independent_review_complete:bool,
                              human_authorized:bool,unresolved_critical_events:int):
    allowed=evidence_verified and independent_review_complete and human_authorized and unresolved_critical_events==0
    return {"authorized":bool(allowed),"decision_authority":"HUMAN_GOVERNANCE",
            "reason":"all external gates satisfied" if allowed else "required gate unsatisfied"}

def assess_temporal_state(now:str,deadline:str|None,last_updated:str|None,stale_after_seconds:int|None):
    current=datetime.fromisoformat(now.replace("Z","+00:00"))
    if current.tzinfo is None: raise ValueError("now requires timezone offset")
    deadline_state=temporal_status(now,deadline)
    if stale_after_seconds is None or last_updated is None: stale_state="STALE_CHECK_NOT_CONFIGURED"
    else:
        updated=datetime.fromisoformat(last_updated.replace("Z","+00:00"))
        if updated.tzinfo is None or stale_after_seconds<0: raise ValueError("last_updated must be timezone-aware and stale_after_seconds nonnegative")
        age=(current-updated).total_seconds()
        stale_state="STALE" if age>stale_after_seconds else "FRESH"
    return {"deadline_status":deadline_state,"freshness_status":stale_state}

def discover_unregistered_events(observations:Sequence[Mapping[str,Any]],registry:Mapping[str,Any]):
    """Propose new event types for review; never mutates or silently expands policy."""
    known={x.get("event") for x in registry.get("events",[]) if isinstance(x,Mapping)}
    candidates={}
    for item in observations:
        kind=item.get("event_type")
        if isinstance(kind,str) and kind.strip() and kind not in known:
            candidates.setdefault(kind,{"event_type":kind,"status":"DISCOVERY_CANDIDATE_REQUIRES_REVIEW",
                "observations":0,"source_ids":set(),"evidence_refs":set()})
            candidates[kind]["observations"]+=1
            if item.get("source_id"): candidates[kind]["source_ids"].add(str(item["source_id"]))
            if item.get("evidence_ref"): candidates[kind]["evidence_refs"].add(str(item["evidence_ref"]))
    return [{**v,"source_ids":sorted(v["source_ids"]),"evidence_refs":sorted(v["evidence_refs"]),
             "severity":"UNASSESSED","probability":None,"policy_change_authorized":False}
            for _,v in sorted(candidates.items())]

def propose_policy_change(current_policy:Mapping[str,Any],proposed_policy:Mapping[str,Any],reason:str):
    old=json.dumps(current_policy,sort_keys=True,separators=(",",":"),allow_nan=False)
    new=json.dumps(proposed_policy,sort_keys=True,separators=(",",":"),allow_nan=False)
    return {"proposal_id":hashlib.sha256((old+"->"+new).encode()).hexdigest(),
            "current_policy_digest":hashlib.sha256(old.encode()).hexdigest(),
            "proposed_policy_digest":hashlib.sha256(new.encode()).hexdigest(),
            "reason":reason,"status":"PROPOSED_REQUIRES_INDEPENDENT_REVIEW",
            "auto_apply":False}

def discover_compound_scenarios(events:Sequence[Event],max_pairs:int=100):
    if max_pairs<1: raise ValueError("max_pairs must be positive")
    out=[]
    for i,a in enumerate(events):
        for b in events[i+1:]:
            pair=sorted((a.event_type,b.event_type))
            sid=hashlib.sha256("|".join(pair).encode()).hexdigest()[:16]
            out.append({"scenario_id":sid,"schema":"imia.eire.scenario-hypothesis.v1",
                "event_types":pair,"status":"HYPOTHESIS_REQUIRES_SIMULATION","probability":None,
                "required_checks":["dependency_interaction","containment_conflict","recovery_order"]})
            if len(out)>=max_pairs: return out
    return out

def validate_registry(registry:Mapping[str,Any]):
    errors=[]
    if registry.get("schema")!=REGISTRY_SCHEMA: errors.append("invalid registry schema")
    items=registry.get("events")
    if not isinstance(items,list): return errors+["events must be a list"]
    seen=set()
    for item in items:
        if not isinstance(item,Mapping): errors.append("event entries must be objects"); continue
        eid=item.get("id")
        if not isinstance(eid,str) or not eid.strip(): errors.append("event id must be non-empty")
        elif eid in seen: errors.append("duplicate event id: "+eid)
        else: seen.add(eid)
        for key in ("category","event","response"):
            if not isinstance(item.get(key),str) or not item.get(key): errors.append(f"{eid}: {key} is required")
        severity=item.get("severity")
        if isinstance(severity,bool) or not isinstance(severity,int) or not 0<=severity<=5:
            errors.append(f"{eid}: severity must be an integer from 0 through 5")
    return errors
