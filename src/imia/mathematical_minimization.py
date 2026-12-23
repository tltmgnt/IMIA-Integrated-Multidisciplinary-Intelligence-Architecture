"""Bounded counterexample minimization and hypothesis-only refinement."""
from __future__ import annotations
import itertools, json
from hashlib import sha256
from typing import Any, Mapping
from imia.counterexample_engine import _holds, _linear_value, search_counterexamples, verify_counterexample_result
from imia.proof_registry import CounterexampleMinimizationEvidence, ConjectureRefinementEvidence, ProofRegistry

MIN_STATUSES = {"MINIMIZED_COUNTEREXAMPLE_FOUND", "MINIMIZATION_NOT_IMPROVED", "MINIMIZATION_INCOMPLETE"}
REFINEMENT_STATUSES = {"REFINEMENT_CANDIDATE_GENERATED", "REFINEMENT_REJECTED_BY_BOUNDED_SEARCH", "REFINEMENT_SURVIVES_BOUNDED_SEARCH", "REFINEMENT_REQUIRES_REVIEW"}

def _digest(value: Any) -> str:
    raw = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode()
    return sha256(raw).hexdigest()

def _valid(spec, assignment, assumptions=None):
    if not isinstance(assignment, Mapping) or set(assignment) != set(spec["variables"]):
        return False
    for name, bounds in spec["variables"].items():
        value = assignment[name]
        if type(value) is not int or not bounds["min"] <= value <= bounds["max"]:
            return False
    selected = spec.get("assumptions", []) if assumptions is None else assumptions
    if not all(_holds(_linear_value(a["coefficients"], assignment), a["sense"], a["rhs"]) for a in selected):
        return False
    claim = spec["claim"]
    return not _holds(_linear_value(claim["coefficients"], assignment), claim["sense"], claim["rhs"])

def minimize_counterexample(specification: Mapping[str, Any], witness: Mapping[str, Any], *, max_states=100_000):
    """Exhaustively minimize by (sum(abs(x)), sorted-variable lexicographic tuple)."""
    if type(max_states) is not int or max_states < 1:
        raise ValueError("max_states must be a positive integer")
    assignment = witness.get("assignment") if isinstance(witness, Mapping) else None
    if not _valid(specification, assignment):
        raise ValueError("witness must satisfy assumptions and falsify the claim")
    names = sorted(specification["variables"])
    domains, total = [], 1
    for name in names:
        b = specification["variables"][name]
        values = list(range(b["min"], b["max"] + 1))
        values.sort(key=lambda x: (abs(x), x))
        domains.append(values)
        total *= len(values)
    best = dict(assignment)
    best_key = (sum(abs(v) for v in best.values()), tuple(best[n] for n in names))
    examined = 0
    for values in itertools.product(*domains):
        if examined >= max_states:
            return {"status":"MINIMIZATION_INCOMPLETE","assignment":best,"states_examined":examined,
                    "states_in_domain":total,"minimality_established":False,
                    "ordering":"sum_abs_then_lexicographic_sorted_variables"}
        examined += 1
        candidate = dict(zip(names, values))
        if _valid(specification, candidate):
            key = (sum(abs(v) for v in values), tuple(values))
            if key < best_key:
                best, best_key = candidate, key
    return {"status":"MINIMIZED_COUNTEREXAMPLE_FOUND" if best != dict(assignment) else "MINIMIZATION_NOT_IMPROVED",
            "assignment":best,"states_examined":examined,"states_in_domain":total,
            "minimality_established":True,"minimality_scope":"declared finite domain only",
            "ordering":"sum_abs_then_lexicographic_sorted_variables"}

def reduce_counterexample_assumptions(specification: Mapping[str, Any], witness: Mapping[str, Any]):
    """Greedy one-pass deletion; locally irreducible, not globally minimum-cardinality."""
    assignment = witness.get("assignment") if isinstance(witness, Mapping) else None
    if not _valid(specification, assignment):
        raise ValueError("witness is invalid for this specification")
    remaining = list(specification.get("assumptions", []))
    removed, index = [], 0
    while index < len(remaining):
        candidate = remaining[:index] + remaining[index+1:]
        if _valid(specification, assignment, candidate):
            removed.append({"original_index":index,"assumption":remaining[index]})
            remaining = candidate
        else:
            index += 1
    return {"status":"ASSUMPTION_SUBSET_MINIMIZED","retained_assumptions":remaining,
            "removed_assumptions":removed,"witness":dict(assignment),
            "minimality":"one-pass greedy deletion; locally irreducible, not globally minimum-cardinality"}

def refine_conjecture_from_counterexample(specification: Mapping[str, Any], witness: Mapping[str, Any], *, max_states_per_branch=100_000):
    """Propose a witness-excluding disjunction, test each linear branch, never accept it."""
    assignment = witness.get("assignment") if isinstance(witness, Mapping) else None
    if not _valid(specification, assignment):
        raise ValueError("witness is invalid for this specification")
    branches = []
    for name in sorted(specification["variables"]):
        value = assignment[name]
        for side, sense, rhs in (("below","<=",value-1),("above",">=",value+1)):
            branch_spec = json.loads(json.dumps(specification))
            branch_spec["assumptions"].append({"coefficients":{name:1},"sense":sense,"rhs":rhs})
            result = search_counterexamples(branch_spec, max_states=max_states_per_branch)
            integrity = verify_counterexample_result(result)
            branches.append({"branch_id":name+":"+side,"guard":{"variable":name,"sense":sense,"rhs":rhs},
                             "status":result["status"] if integrity["valid"] else "SEARCH_INVALID",
                             "result":result,"result_integrity":integrity})
    statuses = [b["status"] for b in branches]
    if "COUNTEREXAMPLE_FOUND" in statuses:
        status = "REFINEMENT_REJECTED_BY_BOUNDED_SEARCH"
    elif all(s == "NO_COUNTEREXAMPLE_WITHIN_BOUNDS" for s in statuses):
        status = "REFINEMENT_SURVIVES_BOUNDED_SEARCH"
    else:
        status = "REFINEMENT_REQUIRES_REVIEW"
    record = {"schema":"imia.conjecture-refinement/1.0","status":status,
              "parent_claim_id":specification.get("claim_id",""),
              "parent_specification_sha256":_digest(specification),"counterexample":dict(assignment),
              "candidate":{"kind":"parent claim restricted by witness-excluding disjunctive guard",
                           "guard":"OR over each variable being below or above its witness coordinate",
                           "branches":[b["guard"] for b in branches],
                           "assumptions":list(specification.get("assumptions",[])),
                           "claim":dict(specification["claim"])},
              "branch_results":branches,"refinement_disposition":"HYPOTHESIS_ONLY",
              "requires_human_review":True,"automatic_claim_promotion":False,
              "limitations":["Bounded branch search is not an unbounded proof.",
                "The guard excludes this witness but does not establish a useful generalization.",
                "Branch-union semantics and the intended theorem require human review."]}
    record["refinement_sha256"] = _digest(record)
    return record

def _copy_registry(registry, **changes):
    fields = {name:list(getattr(registry,name)) for name in (
        "claims","assumptions","dependencies","formal_checks","traceability_reviews","axiom_audits",
        "independent_reproductions","kernel_consensus","adversarial_challenges","counterexample_searches",
        "counterexample_minimizations","conjecture_refinements","invariant_discoveries","conjecture_competitions","theory_syntheses")}
    fields.update(changes)
    return ProofRegistry(**fields)

def _check_registry(registry):
    if not isinstance(registry, ProofRegistry):
        raise TypeError("registry must be a ProofRegistry")
    errors = registry.validate()
    if errors:
        raise ValueError("proof registry must validate: " + "; ".join(errors))

def register_counterexample_minimization(registry: ProofRegistry, *, evidence_id: str, specification, minimization, assumption_reduction):
    _check_registry(registry)
    if not evidence_id.strip() or any(x.id == evidence_id for x in registry.counterexample_minimizations):
        raise ValueError("evidence_id must be non-empty and unique")
    if minimization.get("status") not in MIN_STATUSES or assumption_reduction.get("status") != "ASSUMPTION_SUBSET_MINIMIZED":
        raise ValueError("invalid minimization or assumption-reduction status")
    item = CounterexampleMinimizationEvidence(
        id=evidence_id,claim_id=str(specification.get("claim_id","")),status=minimization["status"],
        specification_sha256=_digest(specification),
        result_sha256=_digest({"minimization":minimization,"assumption_reduction":assumption_reduction}),
        record={"minimization":dict(minimization),"assumption_reduction":dict(assumption_reduction)})
    updated = _copy_registry(registry,counterexample_minimizations=registry.counterexample_minimizations+[item])
    errors = updated.validate()
    if errors: raise ValueError("new evidence failed registry validation: "+"; ".join(errors))
    return updated

def register_conjecture_refinement(registry: ProofRegistry, *, evidence_id: str, refinement: Mapping[str, Any]):
    _check_registry(registry)
    if not evidence_id.strip() or any(x.id == evidence_id for x in registry.conjecture_refinements):
        raise ValueError("evidence_id must be non-empty and unique")
    if refinement.get("status") not in REFINEMENT_STATUSES or refinement.get("refinement_disposition") != "HYPOTHESIS_ONLY":
        raise ValueError("refinement must remain a hypothesis-only candidate")
    if refinement.get("automatic_claim_promotion") is not False:
        raise ValueError("automatic claim promotion is forbidden")
    body = {k:v for k,v in refinement.items() if k != "refinement_sha256"}
    if refinement.get("refinement_sha256") != _digest(body):
        raise ValueError("refinement digest mismatch")
    item = ConjectureRefinementEvidence(
        id=evidence_id,parent_claim_id=refinement.get("parent_claim_id",""),
        status=refinement["status"],source_sha256=refinement["parent_specification_sha256"],
        refinement_sha256=refinement["refinement_sha256"],record=dict(refinement))
    updated = _copy_registry(registry,conjecture_refinements=registry.conjecture_refinements+[item])
    errors = updated.validate()
    if errors: raise ValueError("new evidence failed registry validation: "+"; ".join(errors))
    return updated
