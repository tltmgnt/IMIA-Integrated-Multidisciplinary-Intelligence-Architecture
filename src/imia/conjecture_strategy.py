"""Conjecture decomposition and bounded proof-strategy planning.

This module evaluates encoded candidate lemmas with the bounded linear-integer
counterexample engine and emits explicitly unproved Lean-style proof templates.
It does not prove lemmas, infer valid implications, or verify theorem statements.
"""
from __future__ import annotations

from hashlib import sha256
import json
import re
from typing import Any, Mapping

from imia.counterexample_engine import search_counterexamples


_NAME = re.compile(r"^[A-Za-z][A-Za-z0-9_']*$")


def _digest(value: Any) -> str:
    return sha256(json.dumps(
        value, sort_keys=True, separators=(",", ":"), allow_nan=False
    ).encode("utf-8")).hexdigest()


def _lean_identifier(value: Any, label: str) -> str:
    if not isinstance(value, str) or not _NAME.fullmatch(value):
        raise ValueError(f"{label} must be a valid simple Lean identifier")
    return value


def _lean_expression(relation: Mapping[str, Any]) -> str:
    terms = [
        f"({coefficient} : Int) * {name}"
        for name, coefficient in sorted(relation["coefficients"].items())
    ]
    lhs = " + ".join(terms)
    operator = "=" if relation["sense"] == "==" else relation["sense"]
    return f"({lhs}) {operator} ({relation['rhs']} : Int)"


def _proof_template(
    theorem_name: str, lemma: Mapping[str, Any], variables: Mapping[str, Any],
    assumptions: list[Mapping[str, Any]],
) -> str:
    """Emit a compilable-shape Lean 4 theorem skeleton, not a proof."""
    for name in variables:\n        _lean_identifier(name, "variable name")\n    binders = [f"({name} : Int)" for name in sorted(variables)]
    binders.extend(
        f"(h_assumption_{index} : {_lean_expression(assumption)})"
        for index, assumption in enumerate(assumptions)
    )
    binder_text = " ".join(binders)
    return (
        f"-- UNPROVED TEMPLATE: the `sorry` below is an explicit proof gap.\\n"
        f"theorem {theorem_name} {binder_text} : {_lean_expression(lemma['claim'])} := by\\n"
        f"  -- TODO: prove the proposition from the declared hypotheses.\\n"
        f"  sorry\\n"
    )

def plan_conjecture_proof_strategy(
    conjecture: Mapping[str, Any], *, max_states: int = 100_000
) -> dict[str, Any]:
    """Assess candidate lemmas and produce an auditable, unproved strategy plan.

    Input contains the bounded-counterexample specification fields plus:
      candidate_lemmas: [{id, claim, strategy_hint?}]

    Each lemma is checked independently over the same variables and assumptions.
    Passing bounded search does not establish that it follows from the conjecture
    or that it is sufficient to prove the conjecture.
    """
    if not isinstance(conjecture, Mapping):
        raise ValueError("conjecture must be an object")
    claim_id = conjecture.get("claim_id")
    if not isinstance(claim_id, str) or not claim_id.strip():
        raise ValueError("claim_id must be a non-empty string")
    candidate_lemmas = conjecture.get("candidate_lemmas")
    if not isinstance(candidate_lemmas, list) or not candidate_lemmas:
        raise ValueError("candidate_lemmas must be a non-empty list")

    base = {
        "claim_id": claim_id,
        "variables": conjecture.get("variables"),
        "assumptions": conjecture.get("assumptions", []),
    }
    _validate = search_counterexamples(
        {**base, "claim": conjecture.get("claim")}, max_states=max_states
    )

    ids = []
    plans = []
    for index, lemma in enumerate(candidate_lemmas):
        if not isinstance(lemma, Mapping):
            raise ValueError(f"candidate_lemmas[{index}] must be an object")
        lemma_id = _lean_identifier(lemma.get("id"), f"candidate_lemmas[{index}].id")
        if lemma_id in ids:
            raise ValueError(f"duplicate candidate lemma id: {lemma_id}")
        ids.append(lemma_id)
        lemma_claim = lemma.get("claim")
        if not isinstance(lemma_claim, Mapping):
            raise ValueError(f"{lemma_id}.claim must be an object")
        result = search_counterexamples(
            {**base, "claim_id": f"{claim_id}:{lemma_id}", "claim": lemma_claim},
            max_states=max_states,
        )
        if result["status"] == "COUNTEREXAMPLE_FOUND":
            assessment = "REFUTED_WITHIN_DECLARED_DOMAIN"
            next_step = "Inspect the witness; revise or discard this candidate lemma."
        elif result["status"] == "NO_COUNTEREXAMPLE_WITHIN_BOUNDS":
            assessment = "SURVIVES_BOUNDED_SEARCH"
            next_step = "Attempt a formal derivation and test whether this lemma is useful to the main conjecture."
        else:
            assessment = "SEARCH_INCOMPLETE"
            next_step = "Increase the search budget or narrow the declared domain with justified assumptions."

        strategy_hint = lemma.get("strategy_hint", "DIRECT")
        if strategy_hint not in {"DIRECT", "INDUCTION", "CONTRADICTION", "CASES", "INEQUALITY"}:
            raise ValueError(f"{lemma_id}.strategy_hint is unsupported")
        plans.append({
            "lemma_id": lemma_id,
            "assessment": assessment,
            "counterexample_search": result,
            "strategy_hint": strategy_hint,
            "next_step": next_step,
            "proof_template": _proof_template(lemma_id, lemma, conjecture["variables"], conjecture.get("assumptions", [])),
            "proof_status": "UNPROVED_TEMPLATE",
            "logical_implication_from_conjecture_established": False,
        })

    if any(p["assessment"] == "REFUTED_WITHIN_DECLARED_DOMAIN" for p in plans):
        overall = "CANDIDATE_LEMMAS_REQUIRE_REVISION"
    elif any(p["assessment"] == "SEARCH_INCOMPLETE" for p in plans):
        overall = "BOUNDED_ASSESSMENT_INCOMPLETE"
    else:
        overall = "CANDIDATES_SURVIVE_BOUNDED_SCREENING"

    result = {
        "schema": "imia.conjecture-proof-strategy/1.0",
        "claim_id": claim_id,
        "main_conjecture_bounded_status": _validate["status"],
        "candidate_lemmas": plans,
        "proof_strategy_status": overall,
        "governance": {
            "conjecture_proved": False,
            "candidate_lemmas_proved": False,
            "lemma_implications_verified": False,
            "formal_proof_checker_executed": False,
            "scientific_acceptance": "NOT_EVALUATED",
            "expert_review_required": True,
        },
        "limitations": [
            "Only finite bounded integer linear arithmetic is screened.",
            "A lemma surviving bounded search is not thereby proved.",
            "No logical implication from the conjecture to a candidate lemma is established.",
            "Generated Lean-style templates contain sorry and are intentionally unproved.",
        ],
    }
    result["plan_digest"] = _digest(result)
    return result
