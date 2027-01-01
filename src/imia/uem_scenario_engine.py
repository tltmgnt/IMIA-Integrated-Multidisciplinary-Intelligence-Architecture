"""Bounded UEM-Ω scenario generation and auditable search accounting."""
from __future__ import annotations
from hashlib import sha256
from itertools import islice, product
import json, math, os, tempfile
from pathlib import Path
from typing import Any, Callable, Mapping, Sequence

SEARCH_STATUSES={"SEARCHED","ELIMINATED","UNRESOLVED","UNEXPLORED","EXPANDED","REOPENED"}
FEASIBILITY_STATUSES={"FEASIBLE","INFEASIBLE","UNKNOWN"}
TERMINAL_STATUSES={"SEARCHED","ELIMINATED","UNRESOLVED"}
MATRIX_PATH=Path(__file__).resolve().parents[2]/"docs"/"UEM_OMEGA_EXECUTION_MATRIX_V1.json"

class UEMError(ValueError):
    """Invalid UEM search contract or ledger transition."""

def _canonical(value: Any)->bytes:
    return json.dumps(value,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode("utf-8")

def _digest(value: Any)->str:
    return sha256(_canonical(value)).hexdigest()

def load_execution_matrix(path: str|Path|None=None)->dict[str,Any]:
    """Load matrix and enforce ordered U01-U30 and F01-F25 identities."""
    target=Path(path) if path is not None else MATRIX_PATH
    try: matrix=json.loads(target.read_text(encoding="utf-8"))
    except (OSError,json.JSONDecodeError) as exc: raise UEMError(f"cannot load UEM matrix: {exc}") from exc
    if not isinstance(matrix,dict) or matrix.get("schema_version")!="imia.uem_omega.execution_matrix.v1":
        raise UEMError("unsupported or malformed UEM matrix")
    for field,prefix,count in (("domains","U",30),("failure_modes","F",25)):
        rows=matrix.get(field); expected=[f"{prefix}{i:02d}" for i in range(1,count+1)]
        if not isinstance(rows,list) or [r.get("id") for r in rows if isinstance(r,dict)]!=expected:
            raise UEMError(f"{field} must contain ordered identifiers {expected[0]}..{expected[-1]}")
    return matrix

def _axes(axes: Mapping[str,Sequence[str]])->dict[str,tuple[str,...]]:
    if not isinstance(axes,Mapping) or not axes: raise UEMError("axes must be a non-empty mapping")
    result={}
    for name,values in axes.items():
        if not isinstance(name,str) or not name.strip() or isinstance(values,(str,bytes)) or not isinstance(values,Sequence):
            raise UEMError("axis names must be non-empty and values must be sequences")
        items=tuple(values)
        if not items or any(not isinstance(x,str) or not x.strip() for x in items): raise UEMError(f"axis {name!r} needs non-empty strings")
        if len(set(items))!=len(items): raise UEMError(f"axis {name!r} has duplicates")
        result[name]=items
    return result

def generate_region(axes: Mapping[str,Sequence[str]], *, max_candidates:int,
                    feasibility:Callable[[dict[str,str]],tuple[str,str|None]]|None=None)->tuple[dict[str,Any],list[dict[str,Any]]]:
    """Enumerate a bounded Cartesian prefix; omitted candidates remain unenumerated."""
    normalized=_axes(axes)
    if isinstance(max_candidates,bool) or not isinstance(max_candidates,int) or max_candidates<1: raise UEMError("max_candidates must be positive")
    total=math.prod(len(v) for v in normalized.values())
    region_id="UEM-REG-"+_digest({k:list(v) for k,v in normalized.items()})[:20]
    names=tuple(normalized); rows=[]
    for values in islice(product(*(normalized[n] for n in names)),max_candidates):
        dims=dict(zip(names,values,strict=True)); feasible,reason=("UNKNOWN",None)
        if feasibility is not None:
            decision=feasibility(dict(dims))
            if not isinstance(decision,tuple) or len(decision)!=2: raise UEMError("feasibility evaluator must return (status, reason)")
            feasible,reason=decision
            if feasible not in FEASIBILITY_STATUSES: raise UEMError(f"invalid feasibility status {feasible!r}")
        if feasible=="INFEASIBLE" and (not isinstance(reason,str) or not reason.strip()):
            raise UEMError("INFEASIBLE requires explicit constraint justification")
        cid="UEM-SCN-"+_digest({"region_id":region_id,"dimensions":dims})[:24]
        rows.append({"candidate_id":cid,"region_id":region_id,"dimensions":dims,"feasibility":feasible,
                     "search_status":"ELIMINATED" if feasible=="INFEASIBLE" else "UNEXPLORED",
                     "rationale":reason.strip() if isinstance(reason,str) and reason.strip() else None,
                     "outcome":None,"evidence_refs":[]})
    count=len(rows)
    return ({"region_id":region_id,"axes":{k:list(v) for k,v in normalized.items()},
             "total_candidates":total,"enumerated_candidates":count,"unenumerated_candidates":total-count,
             "enumeration_complete":count==total,"candidate_ids":[r["candidate_id"] for r in rows]},rows)


def _validate_region_candidates(
    region: Mapping[str, Any], candidates: Sequence[dict[str, Any]]
) -> tuple[str, int, int, int, list[str]]:
    """Check the declared Cartesian cardinality and exact enumerated candidate set."""
    rid = region.get("region_id")
    if not isinstance(rid, str) or not rid:
        raise UEMError("region_id must be non-empty")
    axes = _axes(region.get("axes"))
    total = math.prod(len(values) for values in axes.values())
    declared_total = region.get("total_candidates")
    enumerated = region.get("enumerated_candidates")
    omitted = region.get("unenumerated_candidates")
    for label, value in (("total_candidates", declared_total),
                         ("enumerated_candidates", enumerated),
                         ("unenumerated_candidates", omitted)):
        if isinstance(value, bool) or not isinstance(value, int) or value < 0:
            raise UEMError(f"{label} must be a nonnegative integer")
    if declared_total != total or declared_total != enumerated + omitted:
        raise UEMError("region cardinality does not match its declared Cartesian axes")
    if region.get("enumeration_complete") is not (enumerated == declared_total):
        raise UEMError("enumeration_complete conflicts with region cardinalities")
    ids = [row.get("candidate_id") for row in candidates if isinstance(row, dict)]
    if len(ids) != len(candidates) or len(ids) != enumerated or len(set(ids)) != len(ids):
        raise UEMError("candidate IDs do not exactly account for the enumerated prefix")
    if any(not isinstance(candidate_id, str) or not candidate_id for candidate_id in ids):
        raise UEMError("candidate identifiers must be non-empty strings")
    if region.get("candidate_ids") != ids:
        raise UEMError("region candidate_ids do not match the supplied ordered candidates")
    for row in candidates:
        if row.get("region_id") != rid:
            raise UEMError("candidate references a different region")
        dimensions = row.get("dimensions")
        if not isinstance(dimensions, Mapping) or set(dimensions) != set(axes):
            raise UEMError("candidate dimensions do not match declared axes")
        if any(dimensions[key] not in axes[key] for key in axes):
            raise UEMError("candidate contains a value outside the declared finite axes")
        if row.get("search_status") not in SEARCH_STATUSES:
            raise UEMError("candidate has an invalid search status")
        if row.get("feasibility") not in FEASIBILITY_STATUSES:
            raise UEMError("candidate has an invalid feasibility status")
        if row.get("candidate_id", "").startswith("UEM-SCN-"):
            expected = "UEM-SCN-" + _digest(
                {"region_id": rid, "dimensions": dict(dimensions)}
            )[:24]
            if row["candidate_id"] != expected:
                raise UEMError("scenario candidate ID does not match its dimensions")
    return rid, declared_total, enumerated, omitted, ids

class UEMSearchLedger:
    """Append-only transition ledger with hash-chained events and atomic snapshots."""
    def __init__(self)->None:
        self.regions={}; self.candidates={}; self.events=[]

    def _append(self,event:dict[str,Any])->None:
        body={"sequence":len(self.events)+1,"previous_hash":self.events[-1]["event_hash"] if self.events else "0"*64,"event":event}
        self.events.append({**body,"event_hash":_digest(body)})

    def add_region(self,region:dict[str,Any],candidates:Sequence[dict[str,Any]])->None:
        rid, _, enumerated, omitted, ids = _validate_region_candidates(region, candidates)
        if rid in self.regions or any(item in self.candidates for item in ids):
            raise UEMError("region or candidate identifiers already registered")
        self.regions[rid]=json.loads(_canonical(region))
        for row in candidates: self.candidates[row["candidate_id"]]=json.loads(_canonical(row))
        self._append({"kind":"REGION_CREATED","region_id":rid,"candidate_ids":ids,
                      "enumerated":enumerated,"unenumerated":omitted})

    def record_outcome(self,candidate_id:str,status:str,*,outcome:str|None=None,
                       rationale:str|None=None,evidence_refs:Sequence[str]=())->None:
        if candidate_id not in self.candidates: raise UEMError(f"unknown candidate {candidate_id}")
        if status not in SEARCH_STATUSES: raise UEMError(f"unsupported status {status!r}")
        row=self.candidates[candidate_id]; current=row["search_status"]
        if current in TERMINAL_STATUSES and status!="REOPENED": raise UEMError("terminal candidate must be reopened first")
        if status=="SEARCHED" and (not isinstance(outcome,str) or not outcome.strip() or not evidence_refs):
            raise UEMError("SEARCHED requires outcome and evidence")
        if status in {"ELIMINATED","UNRESOLVED"} and (not isinstance(rationale,str) or not rationale.strip()):
            raise UEMError(f"{status} requires rationale")
        if status=="REOPENED" and (current not in TERMINAL_STATUSES or not evidence_refs):
            raise UEMError("REOPENED requires terminal prior state and new evidence")
        if status=="EXPANDED": raise UEMError("use discover() to register an expanded candidate")
        refs=list(evidence_refs)
        if any(not isinstance(x,str) or not x.strip() for x in refs) or len(set(refs))!=len(refs):
            raise UEMError("evidence references must be unique non-empty strings")
        self._append({"kind":"STATUS_CHANGED","candidate_id":candidate_id,"from":current,"to":status,
                      "outcome":outcome,"rationale":rationale,"evidence_refs":refs})
        row.update({"search_status":status,"outcome":outcome,"rationale":rationale,"evidence_refs":refs})

    def discover(self,dimensions:Mapping[str,str],*,trigger:str,evidence_ref:str,
                 source_candidate_id:str|None=None)->str:
        if not isinstance(dimensions,Mapping) or not dimensions or any(
            not isinstance(k,str) or not k.strip() or not isinstance(v,str) or not v.strip() for k,v in dimensions.items()):
            raise UEMError("discovered dimensions must be non-empty strings")
        if not isinstance(trigger,str) or not trigger.strip() or not isinstance(evidence_ref,str) or not evidence_ref.strip():
            raise UEMError("discovery trigger and evidence reference are required")
        if source_candidate_id is not None and source_candidate_id not in self.candidates: raise UEMError("unknown source candidate")
        material={"dimensions":dict(sorted(dimensions.items())),"trigger":trigger.strip(),
                  "evidence_ref":evidence_ref.strip(),"source_candidate_id":source_candidate_id}
        cid="UEM-EXP-"+_digest(material)[:24]
        if cid in self.candidates: raise UEMError("duplicate discovery; reconcile existing candidate")
        rid="UEM-REG-"+_digest({"discovery":material})[:20]
        self.regions[rid]={"region_id":rid,"axes":{k:[v] for k,v in sorted(dimensions.items())},
                           "total_candidates":1,"enumerated_candidates":1,"unenumerated_candidates":0,
                           "enumeration_complete":True,"candidate_ids":[cid],"expanded_from":source_candidate_id}
        self.candidates[cid]={"candidate_id":cid,"region_id":rid,"dimensions":dict(sorted(dimensions.items())),
                              "feasibility":"UNKNOWN","search_status":"EXPANDED","rationale":trigger.strip(),
                              "outcome":None,"evidence_refs":[evidence_ref.strip()]}
        self._append({"kind":"EVENTUALITY_DISCOVERED","candidate_id":cid,"region_id":rid,**material})
        return cid

    def summary(self)->dict[str,Any]:
        counts={s:0 for s in sorted(SEARCH_STATUSES)}
        for row in self.candidates.values(): counts[row["search_status"]]+=1
        total=sum(r["total_candidates"] for r in self.regions.values())
        enumerated=sum(r["enumerated_candidates"] for r in self.regions.values())
        omitted=sum(r["unenumerated_candidates"] for r in self.regions.values())
        complete=all(r["enumeration_complete"] for r in self.regions.values())
        outstanding=counts["UNEXPLORED"]+counts["EXPANDED"]+counts["REOPENED"]
        return {"schema_version":"imia.uem_omega.search_summary.v1","region_count":len(self.regions),
                "declared_candidate_count":total,"enumerated_candidate_count":enumerated,
                "unenumerated_candidate_count":omitted,"enumeration_complete":complete,
                "candidate_status_counts":counts,"outstanding_candidate_count":outstanding,
                "unresolved_candidate_count":counts["UNRESOLVED"],
                "all_enumerated_candidates_terminal":outstanding==0,
                "all_candidates_resolved":outstanding==0 and counts["UNRESOLVED"]==0,
                "interpretation":"Enumeration is relative to declared finite axes. SEARCHED means investigated with evidence, not passed. UNRESOLVED, UNEXPLORED, EXPANDED and REOPENED are not verified."}

    def to_dict(self)->dict[str,Any]:
        body={"schema_version":"imia.uem_omega.search_ledger.v1","regions":self.regions,
              "candidates":self.candidates,"events":self.events}
        return {**body,"snapshot_sha256":_digest(body)}

    def save(self,path:str|Path)->None:
        target=Path(path); target.parent.mkdir(parents=True,exist_ok=True)
        fd,tmp=tempfile.mkstemp(prefix=f".{target.name}.",dir=target.parent)
        try:
            with os.fdopen(fd,"w",encoding="utf-8") as stream:
                json.dump(self.to_dict(),stream,sort_keys=True,indent=2); stream.write("\n")
                stream.flush(); os.fsync(stream.fileno())
            os.replace(tmp,target)
        except Exception:
            try: os.unlink(tmp)
            except FileNotFoundError: pass
            raise

    @classmethod
    def from_dict(cls,payload:Any)->"UEMSearchLedger":
        if not isinstance(payload,dict) or payload.get("schema_version")!="imia.uem_omega.search_ledger.v1":
            raise UEMError("unsupported or malformed UEM ledger")
        body={k:v for k,v in payload.items() if k!="snapshot_sha256"}
        if not isinstance(payload.get("snapshot_sha256"),str) or _digest(body)!=payload["snapshot_sha256"]:
            raise UEMError("snapshot digest mismatch")
        regions,candidates,events=payload.get("regions"),payload.get("candidates"),payload.get("events")
        if not isinstance(regions,dict) or not isinstance(candidates,dict) or not isinstance(events,list):
            raise UEMError("ledger collections malformed")
        previous="0"*64
        for index,envelope in enumerate(events,1):
            if not isinstance(envelope,dict): raise UEMError("event chain contains non-object")
            event_body={k:v for k,v in envelope.items() if k!="event_hash"}
            if envelope.get("sequence")!=index or envelope.get("previous_hash")!=previous: raise UEMError("event chain sequence/predecessor mismatch")
            if not isinstance(envelope.get("event_hash"),str) or _digest(event_body)!=envelope["event_hash"]: raise UEMError("event chain digest mismatch")
            previous=envelope["event_hash"]
        accounted_ids = set()
        for region_id, region in regions.items():
            if not isinstance(region, dict) or region.get("region_id") != region_id:
                raise UEMError("region index is inconsistent")
            region_ids = region.get("candidate_ids")
            if not isinstance(region_ids, list):
                raise UEMError("region candidate_ids must be a list")
            try:
                rows = [candidates[candidate_id] for candidate_id in region_ids]
            except (KeyError, TypeError) as exc:
                raise UEMError("region references an unknown candidate") from exc
            _validate_region_candidates(region, rows)
            if accounted_ids.intersection(region_ids):
                raise UEMError("candidate is assigned to multiple regions")
            accounted_ids.update(region_ids)
        if accounted_ids != set(candidates):
            raise UEMError("orphan candidates exist outside declared regions")
        ledger=cls(); ledger.regions=regions; ledger.candidates=candidates; ledger.events=events
        return ledger

    @classmethod
    def load(cls,path:str|Path)->"UEMSearchLedger":
        try: return cls.from_dict(json.loads(Path(path).read_text(encoding="utf-8")))
        except (OSError,json.JSONDecodeError) as exc: raise UEMError(f"cannot load UEM ledger: {exc}") from exc


def build_upae_certificate(region: Mapping[str, Any], candidates: Sequence[dict[str, Any]]) -> dict[str, Any]:
    """Create a recomputable accounting certificate for one declared finite region.

    This certifies accounting relative to the declared Cartesian axes, not
    execution, feasibility, correctness, or evidence authenticity.
    """
    if not isinstance(region, Mapping):
        raise UEMError("region must be a mapping")
    region_id, total, enumerated, omitted, ids = _validate_region_candidates(region, candidates)
    counts = {status: 0 for status in sorted(SEARCH_STATUSES)}
    for row in candidates:
        counts[row["search_status"]] += 1
    body = {
        "schema_version": "imia.upae_omega.finite_region_certificate.v1",
        "region_id": region_id,
        "declared_axes": region.get("axes"),
        "declared_candidate_count": total,
        "enumerated_candidate_count": enumerated,
        "unenumerated_candidate_count": omitted,
        "enumeration_complete": enumerated == total,
        "candidate_id_set_sha256": _digest(sorted(ids)),
        "candidate_status_counts": counts,
        "claim_boundary": (
            "Accounting certificate only, relative to the declared finite axes and "
            "enumerator. Enumeration is not execution, SEARCHED is not passed, and "
            "this certificate does not establish correctness or feasibility."
        ),
    }
    return {**body, "certificate_sha256": _digest(body)}

def verify_upae_certificate(
    region: Mapping[str, Any],
    candidates: Sequence[dict[str, Any]],
    certificate: Mapping[str, Any],
) -> bool:
    """Recompute a finite-region accounting certificate; malformed inputs fail closed."""
    if not isinstance(certificate, Mapping):
        return False
    expected = build_upae_certificate(region, candidates)
    return dict(certificate) == expected
