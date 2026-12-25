"""Typed evidence-aware proof obligation engine; never infers proof from computation."""
from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping, Sequence
from typing import Any

KINDS={"definition","hypothesis","lemma","theorem","regularity","boundary_case","counterexample_search"}
EVIDENCE={"formal_proof","human_proof_review","computation","assumption","literature","counterexample"}

def _str(v,n):
    if not isinstance(v,str) or not v.strip(): raise ValueError(f"{n} must be a non-empty string")
    return v

def _map(v,n):
    if not isinstance(v,Mapping): raise TypeError(f"{n} must be a mapping")
    return v

def _hash(v):
    try: raw=json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False).encode()
    except (TypeError,ValueError) as e: raise ValueError("record must contain finite JSON-compatible data") from e
    return hashlib.sha256(raw).hexdigest()

def _acyclic(graph):
    visiting=set(); visited=set()
    def visit(node):
        if node in visiting: raise ValueError(f"dependency cycle at {node}")
        if node in visited: return
        visiting.add(node)
        for dep in graph[node]: visit(dep)
        visiting.remove(node); visited.add(node)
    for node in graph: visit(node)

def _has_reviewed_evidence(items, kind):
    """Return whether commit-matched reviewed evidence of kind exists."""
    return any(
        item["kind"] == kind
        and item["status"] == "reviewed"
        and item["commit_matches"]
        for item in items
    )

def evaluate_claim_obligations(*,claim_id:str,claim_statement:str,reviewed_commit:str,obligations:Sequence[Mapping[str,Any]],evidence:Sequence[Mapping[str,Any]],review:Mapping[str,Any]|None=None)->dict[str,Any]:
    _str(claim_id,"claim_id"); _str(claim_statement,"claim_statement"); _str(reviewed_commit,"reviewed_commit")
    if not isinstance(obligations,Sequence) or isinstance(obligations,(str,bytes)) or not obligations: raise ValueError("obligations must be a non-empty sequence")
    if not isinstance(evidence,Sequence) or isinstance(evidence,(str,bytes)): raise TypeError("evidence must be a sequence")
    specs={}; graph={}
    for i,raw in enumerate(obligations):
        item=dict(_map(raw,f"obligations[{i}]")); oid=_str(item.get("id"),"obligation id")
        if oid in specs: raise ValueError(f"duplicate obligation id: {oid}")
        kind=_str(item.get("kind"),f"{oid}.kind")
        if kind not in KINDS: raise ValueError(f"unsupported obligation kind: {kind}")
        _str(item.get("statement"),f"{oid}.statement")
        deps=item.get("depends_on",[])
        if not isinstance(deps,Sequence) or isinstance(deps,(str,bytes)) or any(not isinstance(x,str) for x in deps): raise TypeError(f"{oid}.depends_on must be a sequence of strings")
        specs[oid]=item; graph[oid]=list(deps)
    for oid,deps in graph.items():
        if set(deps)-set(graph): raise ValueError(f"{oid} has unknown dependencies")
    _acyclic(graph)
    grouped={oid:[] for oid in graph}; seen=set()
    for i,raw in enumerate(evidence):
        item=dict(_map(raw,f"evidence[{i}]")); eid=_str(item.get("id"),"evidence id")
        if eid in seen: raise ValueError(f"duplicate evidence id: {eid}")
        seen.add(eid); oid=_str(item.get("obligation_id"),f"{eid}.obligation_id")
        if oid not in graph: raise ValueError(f"{eid} references unknown obligation")
        kind=_str(item.get("kind"),f"{eid}.kind")
        if kind not in EVIDENCE: raise ValueError(f"unsupported evidence kind: {kind}")
        status=_str(item.get("status"),f"{eid}.status")
        if status not in {"submitted","reviewed","rejected"}: raise ValueError(f"unsupported evidence status: {status}")
        _str(item.get("artifact_digest"),f"{eid}.artifact_digest")
        item["commit_matches"]=_str(item.get("source_commit"),f"{eid}.source_commit")==reviewed_commit
        grouped[oid].append(item)
    result={}
    for oid,spec in specs.items():
        items=grouped[oid]
        if _has_reviewed_evidence(items,"counterexample"): state="REFUTED"
        elif spec["kind"]=="hypothesis": state="ASSUMPTION_RECORDED" if _has_reviewed_evidence(items,"assumption") else "OPEN"
        elif spec["kind"]=="counterexample_search": state="SEARCH_RECORDED" if _has_reviewed_evidence(items,"computation") else "OPEN"
        elif _has_reviewed_evidence(items,"formal_proof") and _has_reviewed_evidence(items,"human_proof_review"): state="PROOF_REVIEWED"
        elif _has_reviewed_evidence(items,"formal_proof"): state="PROOF_REVIEW_REQUIRED"
        elif _has_reviewed_evidence(items,"computation"): state="COMPUTATIONALLY_SUPPORTED"
        else: state="OPEN"
        result[oid]={"kind":spec["kind"],"status":state,"depends_on":graph[oid],"evidence_ids":[x["id"] for x in items]}
    refuted=any(x["status"]=="REFUTED" for x in result.values())
    unresolved=[oid for oid,x in result.items() if x["status"] in {"OPEN","COMPUTATIONALLY_SUPPORTED","PROOF_REVIEW_REQUIRED"}]
    review_data=dict(review or {})
    review_ok=not refuted and not unresolved and review_data.get("status")=="verified" and review_data.get("reviewed_commit")==reviewed_commit and bool(review_data.get("reviewer")) and bool(review_data.get("report_digest"))
    if refuted: state="REFUTED"
    elif review_ok: state="PROOF_REVIEWED"
    elif any(x["status"]=="PROOF_REVIEW_REQUIRED" for x in result.values()): state="PROOF_REVIEW_REQUIRED"
    elif any(x["status"]=="COMPUTATIONALLY_SUPPORTED" for x in result.values()): state="COMPUTATIONALLY_SUPPORTED"
    else: state="BLOCKED"
    payload={"schema":"imia.claim-obligations.v1","claim":{"id":claim_id,"statement":claim_statement},"reviewed_commit":reviewed_commit,"obligations":result,"claim_state":state,"unresolved_obligations":unresolved,"review":review_data,"limits":{"computation_is_not_proof":True,"assumptions_are_not_derived":True,"formal_artifact_requires_external_kernel_validation":True,"human_review_does_not_automatically_establish_truth":True}}
    payload["record_fingerprint"]=_hash(payload)
    return payload

def verify_claim_obligations_fingerprint(record:Mapping[str,Any])->bool:
    item=dict(_map(record,"record")); digest=item.pop("record_fingerprint",None)
    return isinstance(digest,str) and len(digest)==64 and digest==_hash(item)
