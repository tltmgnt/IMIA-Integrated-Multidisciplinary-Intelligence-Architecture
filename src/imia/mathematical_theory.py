"""Candidate mathematical theory synthesis from bounded conjecture competition.

Synthesized theories are explanatory hypotheses, not proofs or scientific facts.
"""
from __future__ import annotations
from hashlib import sha256
import json
from typing import Any, Mapping, Sequence
from imia.proof_registry import ProofRegistry, TheorySynthesisEvidence

def _digest(value:Any)->str:
    return sha256(json.dumps(value,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False).encode()).hexdigest()

def _holds(relation:Mapping[str,Any],assignment:Mapping[str,int])->bool:
    coeffs=relation.get("coefficients")
    if not isinstance(coeffs,Mapping) or not coeffs or not set(coeffs).issubset(assignment):
        raise ValueError("relation variables must be present in prediction assignment")
    if any(type(v) is not int for v in coeffs.values()) or type(relation.get("rhs")) is not int:
        raise ValueError("relation coefficients and rhs must be integers")
    lhs=sum(c*assignment[k] for k,c in coeffs.items())
    sense=relation.get("sense")
    ops={"==":lhs==relation["rhs"],"!=":lhs!=relation["rhs"],"<=":lhs<=relation["rhs"],">=":lhs>=relation["rhs"],"<":lhs<relation["rhs"],">":lhs>relation["rhs"]}
    if sense not in ops: raise ValueError("unsupported relation sense")
    return ops[sense]

def _components(candidates:list[dict[str,Any]])->list[list[dict[str,Any]]]:
    remaining={x["candidate_id"]:x for x in candidates}
    result=[]
    while remaining:
        first=min(remaining)
        group=[remaining.pop(first)]
        variables=set(group[0]["relation"]["coefficients"])
        changed=True
        while changed:
            changed=False
            for key,item in list(remaining.items()):
                other=set(item["relation"]["coefficients"])
                candidate_relation = item["relation"]
                conflicts = any(
                    existing["relation"]["coefficients"] == candidate_relation["coefficients"]
                    and existing["relation"].get("sense") == candidate_relation.get("sense") == "=="
                    and existing["relation"].get("rhs") != candidate_relation.get("rhs")
                    for existing in group
                )
                if variables.intersection(other) and not conflicts:
                    group.append(remaining.pop(key))
                    variables.update(other)
                    changed=True
        result.append(sorted(group,key=lambda x:x["candidate_id"]))
    return result

def synthesize_candidate_theories(competition:Mapping[str,Any], *,
        assumptions:Sequence[Mapping[str,Any]]=(),
        dependencies:Sequence[Mapping[str,str]]=(),
        prediction_cases:Sequence[Mapping[str,Any]]=())->dict[str,Any]:
    """Group surviving conjectures, expose structural links, and test predictions."""
    if competition.get("schema")!="imia.conjecture-competition/1.0":
        raise ValueError("unsupported competition artifact")
    body={k:v for k,v in competition.items() if k!="competition_sha256"}
    if competition.get("competition_sha256")!=_digest(body):
        raise ValueError("competition digest mismatch")
    candidates=[x for x in competition.get("candidates",[]) if x.get("disposition")=="SURVIVED_BOUNDED_CHALLENGES"]
    if not isinstance(assumptions,Sequence) or isinstance(assumptions,(str,bytes)):
        raise ValueError("assumptions must be a sequence")
    if not isinstance(dependencies,Sequence) or isinstance(dependencies,(str,bytes)):
        raise ValueError("dependencies must be a sequence")
    if not isinstance(prediction_cases,Sequence) or isinstance(prediction_cases,(str,bytes)):
        raise ValueError("prediction_cases must be a sequence")
    for edge in dependencies:
        if not isinstance(edge,Mapping) or not edge.get("source") or not edge.get("target"):
            raise ValueError("dependency edges require source and target")
    theories=[]
    for index,group in enumerate(_components(candidates)):
        ids={x["candidate_id"] for x in group}
        variables=sorted({v for x in group for v in x["relation"]["coefficients"]})
        relations=[{"candidate_id":x["candidate_id"],"relation":dict(x["relation"])} for x in group]
        internal_conflicts=[]
        for left in relations:
            for right in candidates:
                if left["candidate_id"] == right["candidate_id"]:
                    continue
                a, b = left["relation"], right["relation"]
                if (a["coefficients"] == b["coefficients"]
                        and a.get("sense") == b.get("sense") == "=="
                        and a.get("rhs") != b.get("rhs")):
                    internal_conflicts.append({
                        "left": left["candidate_id"], "right": right["candidate_id"],
                        "reason": "same affine expression assigned different equality constants"})
        relevant_edges=[dict(e) for e in dependencies if e["source"] in ids or e["target"] in ids]
        predictions=[]
        for case_index,case in enumerate(prediction_cases):
            assignment=case.get("assignment",case)
            if not isinstance(assignment,Mapping): raise ValueError("prediction case requires an assignment")
            checks=[]
            for rel in relations:
                if set(rel["relation"]["coefficients"]).issubset(assignment):
                    observed=_holds(rel["relation"],assignment)
                    check={"candidate_id":rel["candidate_id"],"predicted":observed}
                    if "expected" in case:
                        expected=case["expected"].get(rel["candidate_id"])
                        if expected is not None: check["expected"]=expected; check["matches_expected"]=observed is expected
                    checks.append(check)
            predictions.append({"case_id":case.get("case_id",str(case_index)),"checks":checks})
        expected_checks=[c for p in predictions for c in p["checks"] if "matches_expected" in c]
        mismatch_count=sum(not c["matches_expected"] for c in expected_checks)
        theories.append({"theory_id":f"theory-{index+1:03d}-{_digest(relations)[:10]}",
            "candidate_ids":sorted(ids),"relations":relations,"variables":variables,
            "assumptions":[dict(x) for x in assumptions],"dependencies":relevant_edges,
            "internal_conflicts":internal_conflicts,"predictions":predictions,
            "prediction_mismatch_count":mismatch_count,
            "explanatory_coverage":{"candidate_count":len(group),"variable_count":len(variables)},
            "status":"CONTRADICTORY_CANDIDATE" if internal_conflicts else ("PREDICTION_MISMATCH" if mismatch_count else "CANDIDATE_THEORY_FOR_REVIEW")})
    result={"schema":"imia.candidate-theory-synthesis/1.0",
        "status":"THEORIES_SYNTHESIZED" if theories else "NO_SURVIVING_CANDIDATES",
        "theory_count":len(theories),"theories":theories,
        "synthesis_method":"connected components of surviving conjectures joined by shared variables",
        "governance":{"theory_is_proven":False,"scientific_truth_established":False,
            "automatic_claim_promotion":False,"human_review_required":True},
        "limitations":["Variable overlap is a structural grouping heuristic, not a causal relation.",
            "Predictions are evaluations of supplied affine relations only.",
            "Assumptions and dependency edges are caller-supplied and not independently validated.",
            "A non-contradictory theory is not thereby complete, explanatory, or true."]}
    result["synthesis_sha256"]=_digest(result)
    return result

def register_theory_synthesis(registry:ProofRegistry,*,evidence_id:str,claim_id:str,
        source:Mapping[str,Any],synthesis:Mapping[str,Any])->ProofRegistry:
    errors=registry.validate()
    if errors: raise ValueError("registry must validate: "+"; ".join(errors))
    if not evidence_id.strip() or any(x.id==evidence_id for x in registry.theory_syntheses):
        raise ValueError("evidence_id must be non-empty and unique")
    if claim_id not in {c.id for c in registry.claims}: raise ValueError("unknown claim_id")
    if synthesis.get("schema")!="imia.candidate-theory-synthesis/1.0": raise ValueError("unsupported synthesis schema")
    if synthesis.get("governance",{}).get("theory_is_proven") is not False or synthesis.get("governance",{}).get("automatic_claim_promotion") is not False:
        raise ValueError("theory synthesis must remain hypothesis-only")
    body={k:v for k,v in synthesis.items() if k!="synthesis_sha256"}
    if synthesis.get("synthesis_sha256")!=_digest(body): raise ValueError("synthesis digest mismatch")
    item=TheorySynthesisEvidence(id=evidence_id,claim_id=claim_id,status=synthesis.get("status","NO_SURVIVING_CANDIDATES"),
        source_sha256=_digest(source),synthesis_sha256=synthesis["synthesis_sha256"],record=dict(synthesis))
    updated=ProofRegistry(
        claims=list(registry.claims),assumptions=list(registry.assumptions),dependencies=list(registry.dependencies),
        formal_checks=list(registry.formal_checks),traceability_reviews=list(registry.traceability_reviews),
        axiom_audits=list(registry.axiom_audits),independent_reproductions=list(registry.independent_reproductions),
        kernel_consensus=list(registry.kernel_consensus),adversarial_challenges=list(registry.adversarial_challenges),
        counterexample_searches=list(registry.counterexample_searches),
        counterexample_minimizations=list(registry.counterexample_minimizations),
        conjecture_refinements=list(registry.conjecture_refinements),
        invariant_discoveries=list(registry.invariant_discoveries),
        conjecture_competitions=list(registry.conjecture_competitions),
        theory_syntheses=list(registry.theory_syntheses)+[item])
    errors=updated.validate()
    if errors: raise ValueError("theory evidence failed registry validation: "+"; ".join(errors))
    return updated
