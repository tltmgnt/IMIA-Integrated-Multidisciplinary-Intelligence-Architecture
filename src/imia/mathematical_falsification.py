"""Auditable campaigns over IMIA's finite-domain integer counterexample engine.

This executes exhaustive enumeration only within explicitly declared finite
integer domains. It does not invoke Z3/Lean or prove unbounded statements.
"""
from __future__ import annotations

import json
from hashlib import sha256
from typing import Any, Mapping, Sequence

from imia.counterexample_engine import search_counterexamples, verify_counterexample_result
from imia.proof_registry import CounterexampleSearchEvidence, ProofRegistry


ENGINE_ID = "imia.finite_integer_enumeration/1.0"
CASE_STATUSES = {
    "COUNTEREXAMPLE_FOUND", "NO_COUNTEREXAMPLE_WITHIN_BOUNDS",
    "SEARCH_INCOMPLETE", "SEARCH_INVALID",
}


def _digest(value: Any) -> str:
    raw = json.dumps(value, sort_keys=True, separators=(",", ":"),
                     ensure_ascii=False, allow_nan=False).encode("utf-8")
    return sha256(raw).hexdigest()


def run_falsification_campaign(
    cases: Sequence[Mapping[str, Any]], *, default_max_states: int = 100_000,
    campaign_id: str = "IMIA-FALSIFICATION",
) -> dict[str, Any]:
    """Execute bounded searches for a batch of mathematical claim specifications.

    Each case has a unique case_id, a counterexample-engine specification, and
    optional max_states. Invalid cases are retained as SEARCH_INVALID rather
    than aborting the campaign. Witnesses are checked with the independent
    result verifier before being accepted as counterexamples.
    """
    if not isinstance(cases, Sequence) or isinstance(cases, (str, bytes)) or not cases:
        raise ValueError("cases must be a non-empty sequence")
    if type(default_max_states) is not int or default_max_states < 1:
        raise ValueError("default_max_states must be a positive integer")
    if not isinstance(campaign_id, str) or not campaign_id.strip():
        raise ValueError("campaign_id must be non-empty")

    seen: set[str] = set()
    results = []
    for index, case in enumerate(cases):
        if not isinstance(case, Mapping):
            raise ValueError(f"cases[{index}] must be an object")
        case_id = case.get("case_id")
        if not isinstance(case_id, str) or not case_id.strip() or case_id in seen:
            raise ValueError(f"cases[{index}].case_id must be unique and non-empty")
        seen.add(case_id)
        specification = case.get("specification")
        budget = case.get("max_states", default_max_states)
        spec_hash = _digest(specification) if isinstance(specification, Mapping) else _digest({"invalid": repr(specification)})
        try:
            result = search_counterexamples(specification, max_states=budget)
            integrity = verify_counterexample_result(result)
            if not integrity["valid"]:
                status = "SEARCH_INVALID"
            else:
                status = result["status"]
            witness_verified = (
                status == "COUNTEREXAMPLE_FOUND"
                and integrity["valid"] and integrity["witness_present"]
            )
            if status == "COUNTEREXAMPLE_FOUND" and not witness_verified:
                status = "SEARCH_INVALID"
            results.append({
                "case_id": case_id,
                "claim_id": specification.get("claim_id", ""),
                "status": status,
                "specification_sha256": spec_hash,
                "engine": ENGINE_ID,
                "result": result,
                "result_integrity": integrity,
                "witness_independently_rechecked": witness_verified,
            })
        except (TypeError, ValueError, KeyError) as exc:
            results.append({
                "case_id": case_id,
                "claim_id": specification.get("claim_id", "") if isinstance(specification, Mapping) else "",
                "status": "SEARCH_INVALID",
                "specification_sha256": spec_hash,
                "engine": ENGINE_ID,
                "result": None,
                "result_integrity": {"valid": False, "errors": [str(exc)]},
                "witness_independently_rechecked": False,
            })

    statuses = [item["status"] for item in results]
    if "COUNTEREXAMPLE_FOUND" in statuses:
        overall = "COUNTEREXAMPLE_FOUND"
    elif "SEARCH_INVALID" in statuses:
        overall = "SEARCH_INVALID"
    elif "SEARCH_INCOMPLETE" in statuses:
        overall = "SEARCH_INCOMPLETE"
    else:
        overall = "NO_COUNTEREXAMPLE_WITHIN_BOUNDS"
    payload = {
        "schema": "imia.falsification-campaign/1.0",
        "campaign_id": campaign_id,
        "engine": ENGINE_ID,
        "status": overall,
        "case_count": len(results),
        "counts": {status: statuses.count(status) for status in sorted(CASE_STATUSES)},
        "cases": results,
        "governance": {
            "counterexample_witnesses_rechecked": True,
            "no_counterexample_means_theorem_proved": False,
            "claim_rejected_automatically": False,
            "scientific_acceptance": "NOT_EVALUATED",
            "tect_x_automatic_promotion": False,
            "human_mathematical_review_required": True,
        },
        "limitations": [
            "Search is exhaustive only over each caller-declared finite integer domain.",
            "A bounded no-counterexample result is not an unbounded proof.",
            "The engine supports linear integer relations only.",
            "No Z3, Lean, SMT, nonlinear, real-analysis, or symbolic solver is invoked.",
            "Counterexample witnesses falsify the encoded specification, not necessarily the intended informal theorem.",
        ],
    }
    payload["campaign_sha256"] = _digest(payload)
    return payload


def register_falsification_campaign(
    registry: ProofRegistry, *, campaign: Mapping[str, Any]
) -> ProofRegistry:
    """Persist each case result without changing claim status."""
    if not isinstance(registry, ProofRegistry):
        raise TypeError("registry must be a ProofRegistry")
    errors = registry.validate()
    if errors:
        raise ValueError("proof registry must validate: " + "; ".join(errors))
    if not isinstance(campaign, Mapping) or campaign.get("schema") != "imia.falsification-campaign/1.0":
        raise ValueError("unsupported falsification campaign")
    claimed_campaign_hash = campaign.get("campaign_sha256")
    campaign_body = {key: value for key, value in campaign.items() if key != "campaign_sha256"}
    if not isinstance(claimed_campaign_hash, str) or _digest(campaign_body) != claimed_campaign_hash:
        raise ValueError("campaign digest mismatch")
    cases = campaign.get("cases")
    if not isinstance(cases, list) or not cases:
        raise ValueError("campaign must contain case results")
    existing = {item.id for item in registry.counterexample_searches}
    evidence = []
    for item in cases:
        case_id = item.get("case_id")
        evidence_id = f"{campaign.get('campaign_id')}:{case_id}"
        if evidence_id in existing:
            raise ValueError(f"duplicate counterexample-search evidence id: {evidence_id}")
        status = item.get("status")
        if status not in CASE_STATUSES:
            raise ValueError(f"invalid counterexample-search status: {evidence_id}")
        spec_hash = item.get("specification_sha256")
        result_hash = _digest(item)
        if not isinstance(spec_hash, str) or len(spec_hash) != 64:
            raise ValueError(f"invalid specification digest: {evidence_id}")
        claim_id = item.get("claim_id", "")
        if not isinstance(claim_id, str):
            claim_id = ""
        # Keep unlinked campaign cases as evidence without creating a dangling
        # registry foreign key. The original claim_id remains in item.record.
        if claim_id not in {claim.id for claim in registry.claims}:
            claim_id = ""
        evidence.append(CounterexampleSearchEvidence(
            id=evidence_id, claim_id=claim_id, status=status,
            specification_sha256=spec_hash, result_sha256=result_hash,
            record=dict(item),
        ))
        existing.add(evidence_id)
    updated = ProofRegistry(
        claims=list(registry.claims), assumptions=list(registry.assumptions),
        dependencies=list(registry.dependencies), formal_checks=list(registry.formal_checks),
        traceability_reviews=list(registry.traceability_reviews),
        axiom_audits=list(registry.axiom_audits),
        independent_reproductions=list(registry.independent_reproductions),
        kernel_consensus=list(registry.kernel_consensus),
        adversarial_challenges=list(registry.adversarial_challenges),
        counterexample_searches=list(registry.counterexample_searches) + evidence,
        counterexample_minimizations=list(registry.counterexample_minimizations),
        conjecture_refinements=list(registry.conjecture_refinements),
        invariant_discoveries=list(registry.invariant_discoveries),
        conjecture_competitions=list(registry.conjecture_competitions),
        theory_syntheses=list(registry.theory_syntheses),
    )
    final_errors = updated.validate()
    if final_errors:
        raise ValueError("falsification evidence failed registry validation: " + "; ".join(final_errors))
    return updated
