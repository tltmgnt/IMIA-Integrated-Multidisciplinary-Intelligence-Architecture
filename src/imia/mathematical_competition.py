"""Deterministic competition and adversarial elimination of empirical conjectures.

Scores rank bounded empirical support. They are not probabilities, proofs, or
claims of universal truth. No candidate can promote a parent claim.
"""
from __future__ import annotations
from hashlib import sha256
import json
from typing import Any, Mapping, Sequence
from imia.counterexample_engine import search_counterexamples
from imia.proof_registry import ConjectureCompetitionEvidence, ProofRegistry

STATUSES={"COMPETITION_COMPLETE","NO_CANDIDATES","COMPETITION_INCOMPLETE","REQUIRES_HUMAN_REVIEW"}

def _digest(value:Any)->str:
    return sha256(json.dumps(value,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False).encode()).hexdigest()

def _relation_holds(relation:Mapping[str,Any],assignment:Mapping[str,int])->bool:
    coeffs=relation.get("coefficients")
    if not isinstance(coeffs,Mapping) or not coeffs or not set(coeffs).issubset(assignment):
        raise ValueError("candidate relation has invalid or unavailable variables")
    if any(type(v) is not int for v in coeffs.values()) or type(relation.get("rhs")) is not int:
        raise ValueError("candidate coefficients and rhs must be integers")
    lhs=sum(c*assignment[name] for name,c in coeffs.items())
    sense=relation.get("sense")
    return {"==":lhs==relation["rhs"],"!=":lhs!=relation["rhs"],"<=":lhs<=relation["rhs"],">=":lhs>=relation["rhs"],"<":lhs<relation["rhs"],">":lhs>relation["rhs"]}.get(sense,False)

def compete_conjectures(candidate_sets:Sequence[Mapping[str,Any]], *,
                        training_samples:Sequence[Mapping[str,Any]],
                        validation_samples:Sequence[Mapping[str,Any]],
                        expanded_specifications:Sequence[Mapping[str,Any]],
                        max_states:int=100_000)->dict[str,Any]:
    """Challenge, score, and rank affine candidate relations using explicit bounded evidence."""
    if not isinstance(candidate_sets,Sequence) or isinstance(candidate_sets,(str,bytes)):
        raise ValueError("candidate_sets must be a sequence")
    if not training_samples or not validation_samples or not expanded_specifications:
        raise ValueError("training, validation, and expanded specifications are required")
    if type(max_states) is not int or max_states<1: raise ValueError("max_states must be positive")
    candidates={}
    for group_index,group in enumerate(candidate_sets):
        for item_index,item in enumerate(group.get("candidates",[])):
            relation=item.get("relation")
            if not isinstance(relation,Mapping): raise ValueError("candidate relation is required")
            candidate_id=f"g{group_index}-c{item_index}-{_digest(relation)[:10]}"
            candidates[candidate_id]={"candidate_id":candidate_id,"relation":dict(relation)}
    if not candidates:
        result={"schema":"imia.conjecture-competition/1.0","status":"NO_CANDIDATES",
                "candidates":[],"winner_candidate_id":None,"automatic_claim_promotion":False,
                "theorem_established":False,"requires_human_review":True}
        result["competition_sha256"]=_digest(result)
        return result
    specs_results=[]
    for spec in expanded_specifications:
        run=search_counterexamples(spec,max_states=max_states)
        specs_results.append({"claim_id":spec.get("claim_id"),"status":run["status"],
                              "search_status":run["status"],
                              "counterexample":run.get("counterexample"),"search":run.get("search")})
    reports=[]
    for candidate_id,candidate in candidates.items():
        relation=candidate["relation"]
        train=[_relation_holds(relation,s.get("assignment",s)) for s in training_samples]
        valid=[_relation_holds(relation,s.get("assignment",s)) for s in validation_samples]
        expanded_checks=[]
        for run in specs_results:
            witness=run["counterexample"]
            if witness:
                assignment=witness["assignment"]
                expanded_checks.append({"claim_id":run["claim_id"],"search_status":run["status"],
                                         "holds":_relation_holds(relation,assignment),"assignment":assignment})
            else:
                expanded_checks.append({"claim_id":run["claim_id"],"search_status":run["status"],
                                         "holds":None,"assignment":None})
        validation_rate=sum(valid)/len(valid)
        training_rate=sum(train)/len(train)
        observed=[x["holds"] for x in expanded_checks if x["holds"] is not None]
        expanded_rate=(sum(observed)/len(observed)) if observed else None
        failed_validation=not all(valid)
        failed_expanded=any(x["holds"] is False for x in expanded_checks)
        incomplete=any(x["search_status"]=="SEARCH_INCOMPLETE" for x in specs_results)
        if failed_validation or failed_expanded:
            disposition="ELIMINATED_BY_COUNTEREXAMPLE"
        elif incomplete or expanded_rate is None:
            disposition="INCOMPLETE_REQUIRES_REVIEW"
        else:
            disposition="SURVIVED_BOUNDED_CHALLENGES"
        complexity=sum(abs(v) for v in relation["coefficients"].values())
        score=(0.35*training_rate+0.40*validation_rate+
               0.25*(expanded_rate if expanded_rate is not None else 0.0)-
               0.01*complexity)
        reports.append({"candidate_id":candidate_id,"relation":relation,
                        "training_support":training_rate,"validation_support":validation_rate,
                        "expanded_witness_support":expanded_rate,"complexity_l1":complexity,
                        "score":round(score,8),"disposition":disposition,
                        "training_count":len(train),"validation_count":len(valid),
                        "expanded_witness_checks":expanded_checks})
    reports.sort(key=lambda r:(r["disposition"]!="SURVIVED_BOUNDED_CHALLENGES",-r["score"],r["complexity_l1"],r["candidate_id"]))
    survivors=[r for r in reports if r["disposition"]=="SURVIVED_BOUNDED_CHALLENGES"]
    winner=survivors[0]["candidate_id"] if survivors else None
    incomplete=any(r["disposition"]=="INCOMPLETE_REQUIRES_REVIEW" for r in reports)
    status="REQUIRES_HUMAN_REVIEW" if incomplete else "COMPETITION_COMPLETE"
    result={"schema":"imia.conjecture-competition/1.0","status":status,
            "candidate_count":len(reports),"candidates":reports,
            "winner_candidate_id":winner,
            "ranking_policy":"survivors first, then weighted empirical support minus coefficient L1 complexity",
            "score_weights":{"training_support":0.35,"validation_support":0.40,"expanded_witness_support":0.25,"complexity_penalty":0.01},
            "expanded_searches":specs_results,
            "governance":{"winner_is_proven":False,"theorem_established":False,
                          "automatic_claim_promotion":False,"parent_claim_rejection":False,
                          "eliminated_candidates_retained":True,"human_review_required":True},
            "limitations":["Scores are deterministic heuristics, not probabilities or statistical confidence.",
             "A candidate is eliminated only relative to supplied samples and returned bounded counterexamples.",
             "No counterexample found in a finite domain is not proof.",
             "The candidate language is limited to the supplied integer affine relations."]}
    result["competition_sha256"]=_digest(result)
    return result

def register_conjecture_competition(registry:ProofRegistry,*,evidence_id:str,
                                    claim_id:str,source:Mapping[str,Any],
                                    competition:Mapping[str,Any])->ProofRegistry:
    errors=registry.validate()
    if errors: raise ValueError("registry must validate: "+"; ".join(errors))
    if not evidence_id.strip() or any(x.id==evidence_id for x in registry.conjecture_competitions):
        raise ValueError("evidence_id must be non-empty and unique")
    if claim_id not in {c.id for c in registry.claims}: raise ValueError("unknown claim_id")
    if competition.get("schema")!="imia.conjecture-competition/1.0": raise ValueError("unsupported competition schema")
    if competition.get("automatic_claim_promotion") is True or competition.get("theorem_established") is True:
        raise ValueError("competition cannot establish or promote a theorem")
    body={k:v for k,v in competition.items() if k!="competition_sha256"}
    if competition.get("competition_sha256")!=_digest(body): raise ValueError("competition digest mismatch")
    item=ConjectureCompetitionEvidence(id=evidence_id,claim_id=claim_id,
        status=competition.get("status","REQUIRES_HUMAN_REVIEW"),
        source_sha256=_digest(source),competition_sha256=competition["competition_sha256"],
        record=dict(competition))
    updated=ProofRegistry(
        claims=list(registry.claims),assumptions=list(registry.assumptions),dependencies=list(registry.dependencies),
        formal_checks=list(registry.formal_checks),traceability_reviews=list(registry.traceability_reviews),
        axiom_audits=list(registry.axiom_audits),independent_reproductions=list(registry.independent_reproductions),
        kernel_consensus=list(registry.kernel_consensus),adversarial_challenges=list(registry.adversarial_challenges),
        counterexample_searches=list(registry.counterexample_searches),
        counterexample_minimizations=list(registry.counterexample_minimizations),
        conjecture_refinements=list(registry.conjecture_refinements),
        invariant_discoveries=list(registry.invariant_discoveries),
        conjecture_competitions=list(registry.conjecture_competitions)+[item],
        theory_syntheses=list(registry.theory_syntheses))
    errors=updated.validate()
    if errors: raise ValueError("competition evidence failed registry validation: "+"; ".join(errors))
    return updated
