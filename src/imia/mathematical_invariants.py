"""Empirical affine-invariant discovery from bounded counterexample samples.

Patterns are hypotheses over observed witnesses, never mathematical proofs.
Expanded-domain checks only test witnesses returned by the bounded search engine.
"""
from __future__ import annotations
from hashlib import sha256
from itertools import product
import json
from typing import Any, Mapping, Sequence
from imia.counterexample_engine import search_counterexamples
from imia.proof_registry import InvariantDiscoveryEvidence, ProofRegistry

STATUSES = {"CANDIDATES_DISCOVERED","NO_CANDIDATES_FOUND","EXPANDED_DOMAIN_MISMATCH","EXPANDED_DOMAIN_SURVIVAL","EXPANDED_DOMAIN_INCOMPLETE","DISCOVERY_REQUIRES_REVIEW"}

def _digest(value: Any) -> str:
    return sha256(json.dumps(value,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False).encode()).hexdigest()

def _normalize_samples(samples: Sequence[Mapping[str, Any]]) -> tuple[list[str], list[dict[str,int]]]:
    if not isinstance(samples, Sequence) or isinstance(samples,(str,bytes)) or not samples:
        raise ValueError("at least one witness sample is required")
    normalized=[]
    names=None
    for index,item in enumerate(samples):
        assignment=item.get("assignment") if isinstance(item,Mapping) and "assignment" in item else item
        if not isinstance(assignment,Mapping) or not assignment:
            raise ValueError(f"sample {index} must contain a non-empty assignment")
        if any(not isinstance(k,str) or not k for k in assignment):
            raise ValueError(f"sample {index} has invalid variable names")
        if any(type(v) is not int for v in assignment.values()):
            raise ValueError(f"sample {index} values must be integers")
        current=sorted(assignment)
        if names is None: names=current
        if current != names:
            raise ValueError("all samples must have the same variable set")
        normalized.append({k:assignment[k] for k in names})
    return names,normalized

def discover_affine_invariants(samples: Sequence[Mapping[str, Any]], *,
                               coefficient_bound: int=2, max_candidates: int=500,
                               min_variables: int=2, max_vectors: int=100_000) -> dict[str,Any]:
    """Enumerate low-complexity exact affine equalities shared by all supplied samples."""
    if type(coefficient_bound) is not int or coefficient_bound < 1:
        raise ValueError("coefficient_bound must be a positive integer")
    if type(max_candidates) is not int or max_candidates < 1:
        raise ValueError("max_candidates must be a positive integer")
    if type(min_variables) is not int or min_variables < 1:
        raise ValueError("min_variables must be a positive integer")
    if type(max_vectors) is not int or max_vectors < 1:
        raise ValueError("max_vectors must be a positive integer")
    names,points=_normalize_samples(samples)
    candidates={}
    coefficients_range=range(-coefficient_bound,coefficient_bound+1)
    examined=0
    truncated=False
    for coeffs in product(coefficients_range,repeat=len(names)):
        if examined >= max_vectors:
            truncated=True
            break
        examined+=1
        nonzero=[i for i,c in enumerate(coeffs) if c]
        if len(nonzero)<min_variables: continue
        if coeffs[nonzero[0]]<0: continue
        rhs=sum(c*points[0][name] for c,name in zip(coeffs,names))
        if not all(sum(c*p[name] for c,name in zip(coeffs,names))==rhs for p in points):
            continue
        relation={"coefficients":{name:c for name,c in zip(names,coeffs) if c},
                  "sense":"==","rhs":rhs}
        key=json.dumps(relation,sort_keys=True,separators=(",",":"))
        complexity=sum(abs(c) for c in coeffs)
        candidates[key]={"relation":relation,"complexity_l1":complexity,
                         "sample_count":len(points),"support":"all supplied samples"}
        if len(candidates)>=max_candidates:
            truncated=True
            break
    ordered=sorted(candidates.values(),key=lambda x:(x["complexity_l1"],len(x["relation"]["coefficients"]),json.dumps(x["relation"],sort_keys=True)))
    return {"schema":"imia.affine-invariant-candidates/1.0",
            "status":"CANDIDATES_DISCOVERED" if ordered else "NO_CANDIDATES_FOUND",
            "variables":names,"sample_count":len(points),"coefficient_bound":coefficient_bound,
            "candidate_count":len(ordered),"candidates":ordered,
            "enumeration_truncated":truncated,"coefficient_vectors_examined":examined,"max_vectors":max_vectors,
            "interpretation":"empirical affine equalities over supplied witness samples only",
            "proof_of_invariant":False,"automatic_claim_promotion":False}

def evaluate_invariants_on_samples(candidates: Sequence[Mapping[str,Any]],
                                   validation_samples: Sequence[Mapping[str,Any]]) -> dict[str,Any]:
    """Evaluate discovered equalities on a separately supplied validation witness set."""
    names,points=_normalize_samples(validation_samples)
    results=[]
    for item in candidates:
        relation=item["relation"]
        coeffs=relation["coefficients"]
        if not set(coeffs).issubset(names):
            raise ValueError("candidate references variables absent from validation samples")
        failures=[]
        for i,p in enumerate(points):
            lhs=sum(c*p[name] for name,c in coeffs.items())
            if lhs!=relation["rhs"]: failures.append({"sample_index":i,"lhs":lhs,"rhs":relation["rhs"]})
        results.append({"relation":dict(relation),"status":"SAMPLE_VALIDATION_MATCH" if not failures else "SAMPLE_VALIDATION_MISMATCH",
                        "validation_count":len(points),"failures":failures})
    return {"status":"VALIDATION_COMPLETE","results":results,
            "interpretation":"holdout agreement is empirical and does not establish a universal invariant"}

def evaluate_invariants_on_expanded_domains(candidates: Sequence[Mapping[str,Any]],
                                        specifications: Sequence[Mapping[str,Any]], *,
                                        max_states: int=100_000) -> dict[str,Any]:
    """Search expanded finite domains and test each newly found counterexample against candidates."""
    if type(max_states) is not int or max_states<1: raise ValueError("max_states must be positive")
    if not specifications: raise ValueError("at least one expanded-domain specification is required")
    runs=[]
    for spec in specifications:
        result=search_counterexamples(spec,max_states=max_states)
        witness=result.get("counterexample")
        checks=[]
        if witness:
            assignment=witness["assignment"]
            for candidate in candidates:
                rel=candidate["relation"]
                if not set(rel["coefficients"]).issubset(assignment):
                    raise ValueError("candidate variables do not match expanded-domain witness")
                lhs=sum(c*assignment[name] for name,c in rel["coefficients"].items())
                checks.append({"relation":dict(rel),"holds":lhs==rel["rhs"],"lhs":lhs,"rhs":rel["rhs"]})
        runs.append({"claim_id":spec.get("claim_id"),"search_status":result["status"],
                     "counterexample":witness,"invariant_checks":checks,"search":result["search"]})
    mismatches=[r for r in runs for c in r["invariant_checks"] if not c["holds"]]
    incomplete=any(r["search_status"]=="SEARCH_INCOMPLETE" for r in runs)
    if mismatches: status="EXPANDED_DOMAIN_MISMATCH"
    elif incomplete: status="EXPANDED_DOMAIN_INCOMPLETE"
    elif any(r["counterexample"] for r in runs): status="EXPANDED_DOMAIN_SURVIVAL"
    else: status="DISCOVERY_REQUIRES_REVIEW"
    return {"status":status,"runs":runs,"mismatch_count":len(mismatches),
            "interpretation":"candidate matched observed expanded-domain counterexamples only; absence of a witness is not proof",
            "proof_of_invariant":False,"automatic_claim_promotion":False,
            "requires_human_review":True}

def run_invariant_discovery(samples, validation_samples, expanded_specifications, *,
                            coefficient_bound=2,max_candidates=500,max_states=100_000):
    discovery=discover_affine_invariants(samples,coefficient_bound=coefficient_bound,max_candidates=max_candidates)
    validation=evaluate_invariants_on_samples(discovery["candidates"],validation_samples) if discovery["candidates"] else {"status":"NOT_RUN","results":[]}
    expanded=evaluate_invariants_on_expanded_domains(discovery["candidates"],expanded_specifications,max_states=max_states) if discovery["candidates"] else {"status":"DISCOVERY_REQUIRES_REVIEW","runs":[],"mismatch_count":0,"proof_of_invariant":False,"automatic_claim_promotion":False}
    validation_mismatch=any(r["status"]=="SAMPLE_VALIDATION_MISMATCH" for r in validation["results"])
    if validation_mismatch: status="EXPANDED_DOMAIN_MISMATCH"
    elif not discovery["candidates"]: status="NO_CANDIDATES_FOUND"
    else: status=expanded["status"]
    record={"schema":"imia.invariant-discovery/1.0","status":status,
            "discovery":discovery,"validation":validation,"expanded_domain":expanded,
            "evidence_scope":"bounded counterexample samples and explicitly declared expanded finite domains",
            "hypothesis_only":True,"proof_of_invariant":False,"automatic_claim_promotion":False,
            "requires_human_review":True}
    record["result_sha256"]=_digest(record)
    return record

def register_invariant_discovery(registry: ProofRegistry, *, evidence_id: str,
                                 claim_id: str, source: Mapping[str,Any],
                                 discovery: Mapping[str,Any]) -> ProofRegistry:
    errors=registry.validate()
    if errors: raise ValueError("registry must validate: "+"; ".join(errors))
    if not evidence_id.strip() or any(x.id==evidence_id for x in registry.invariant_discoveries):
        raise ValueError("evidence_id must be non-empty and unique")
    if claim_id not in {c.id for c in registry.claims}: raise ValueError("unknown claim_id")
    if discovery.get("status") not in STATUSES or discovery.get("automatic_claim_promotion") is not False or discovery.get("proof_of_invariant") is not False:
        raise ValueError("discovery must remain an empirical, non-promoting hypothesis")
    body={k:v for k,v in discovery.items() if k!="result_sha256"}
    if discovery.get("result_sha256")!=_digest(body): raise ValueError("discovery digest mismatch")
    item=InvariantDiscoveryEvidence(id=evidence_id,claim_id=claim_id,status=discovery["status"],
        source_sha256=_digest(source),result_sha256=discovery["result_sha256"],record=dict(discovery))
    updated=ProofRegistry(
        claims=list(registry.claims),assumptions=list(registry.assumptions),dependencies=list(registry.dependencies),
        formal_checks=list(registry.formal_checks),traceability_reviews=list(registry.traceability_reviews),
        axiom_audits=list(registry.axiom_audits),independent_reproductions=list(registry.independent_reproductions),
        kernel_consensus=list(registry.kernel_consensus),adversarial_challenges=list(registry.adversarial_challenges),
        counterexample_searches=list(registry.counterexample_searches),
        counterexample_minimizations=list(registry.counterexample_minimizations),
        conjecture_refinements=list(registry.conjecture_refinements),
        invariant_discoveries=list(registry.invariant_discoveries)+[item],
        conjecture_competitions=list(registry.conjecture_competitions),
        theory_syntheses=list(registry.theory_syntheses))
    errors=updated.validate()
    if errors: raise ValueError("invariant evidence failed registry validation: "+"; ".join(errors))
    return updated
