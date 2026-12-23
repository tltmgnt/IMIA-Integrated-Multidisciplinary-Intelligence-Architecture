"""Milestone 39: strict proof-completion gates for Millennium Problem campaigns.

A computational result is not a theorem proof. This module records bounded
campaign baselines and evaluates proof-completion evidence without executing
proofs, authenticating reviewers, or asserting Clay prize acceptance.
"""
from __future__ import annotations

from hashlib import sha256
import json
from typing import Any, Mapping

GATE_IDS = (
    "exact_problem_formalization",
    "research_gap_identification",
    "novel_theorem_or_counterexample",
    "complete_proof_derivation",
    "formal_verification",
    "independent_reproduction",
    "independent_expert_review",
)

# Explicitly records the limited scope described in the six-campaign report.
CAMPAIGN_BASELINES: dict[str, dict[str, str]] = {
    "riemann-hypothesis": {
        "tested": "Numerical partial sum with 25,000 terms and two implementations.",
        "limitation": "Finite numerical agreement does not establish the location of every nontrivial zero.",
    },
    "p-vs-np": {
        "tested": "All 16 assignments of one small SAT instance.",
        "limitation": "One bounded instance does not establish a uniform complexity-class separation or equality.",
    },
    "navier-stokes": {
        "tested": "A surrogate heat-equation calculation.",
        "limitation": "A heat-equation surrogate does not prove global regularity or a qualifying singularity for 3D incompressible Navier–Stokes.",
    },
    "yang-mills-mass-gap": {
        "tested": "A compact U(1) toy model.",
        "limitation": "U(1) is not the required non-Abelian theory and does not establish the required continuum construction or mass gap.",
    },
    "birch-swinnerton-dyer": {
        "tested": "Finite-field point counts.",
        "limitation": "Finite point counts do not prove the analytic/algebraic rank relationship or the full leading-term formula.",
    },
    "hodge-conjecture": {
        "tested": "Synthetic matrix-rank calculations.",
        "limitation": "Matrix rank does not show that every qualifying rational Hodge class is algebraic.",
    },
}

def _canonical_digest(value: Any) -> str:
    payload = json.dumps(value, sort_keys=True, separators=(",", ":"),
                         ensure_ascii=False, allow_nan=False).encode("utf-8")
    return sha256(payload).hexdigest()

def campaign_baseline(problem_id: str) -> dict[str, Any]:
    """Return the documented bounded baseline; never treat it as proof evidence."""
    if problem_id not in CAMPAIGN_BASELINES:
        raise KeyError(f"unknown Millennium problem: {problem_id}")
    return {
        "problem_id": problem_id,
        **CAMPAIGN_BASELINES[problem_id],
        "evidence_class": "BOUNDED_COMPUTATIONAL_BASELINE",
        "campaign_status": "NOT_VERIFIED",
        "solution_claim": False,
        "independent_external_reproduction": "OUTSTANDING",
        "campaign_preregistration": "NOT_SUPPLIED",
    }

def evaluate_proof_completion(
    *,
    problem_id: str,
    exact_statement: Mapping[str, Any],
    research_gap: Mapping[str, Any],
    mathematical_contribution: Mapping[str, Any],
    proof: Mapping[str, Any],
    formal_verification: Mapping[str, Any],
    independent_reproduction: Mapping[str, Any],
    expert_review: Mapping[str, Any],
) -> dict[str, Any]:
    """Evaluate evidence presence and declared outcomes for all seven gates.

    Inputs are evidence declarations. This function does not verify their truth,
    run Lean, authenticate signers, or decide whether a proof solves the Clay
    formulation. Those checks require trusted external processes.
    """
    if problem_id not in CAMPAIGN_BASELINES:
        raise KeyError(f"unknown Millennium problem: {problem_id}")

    def nonempty(record: Mapping[str, Any], keys: tuple[str, ...]) -> bool:
        return isinstance(record, Mapping) and all(
            isinstance(record.get(key), str) and bool(record[key].strip())
            for key in keys
        )

    statement_ok = (
        nonempty(exact_statement, ("statement_text", "statement_sha256", "source_url"))
        and len(exact_statement["statement_sha256"]) == 64
        and exact_statement.get("quantifiers_explicit") is True
        and exact_statement.get("assumptions_explicit") is True
        and exact_statement.get("expert_statement_fidelity_review") is True
    )
    gap_ok = (
        nonempty(research_gap, ("known_results_review_ref", "unproved_gap", "dependency_map_ref"))
        and research_gap.get("literature_review_complete") is True
    )
    contribution_ok = (
        nonempty(mathematical_contribution, ("contribution_type", "statement", "artifact_ref"))
        and mathematical_contribution.get("contribution_type") in {"THEOREM", "COUNTEREXAMPLE"}
        and mathematical_contribution.get("novelty_review_ref")
    )
    proof_ok = (
        nonempty(proof, ("proof_artifact_ref", "proof_digest", "dependency_manifest_ref"))
        and len(proof["proof_digest"]) == 64
        and proof.get("all_lemmas_included") is True
        and proof.get("all_assumptions_declared") is True
        and proof.get("complete_argument_review_ref")
    )
    formal_ok = (
        nonempty(formal_verification, ("proof_assistant", "version", "run_ref", "verified_statement_digest"))
        and formal_verification.get("result") == "PASSED"
        and formal_verification.get("unacknowledged_axioms") == []
        and formal_verification.get("axiom_audit_ref")
        and formal_verification.get("statement_correspondence_review_ref")
        and formal_verification.get("verified_statement_digest") == exact_statement.get("statement_sha256")
        and formal_verification.get("proof_digest") == proof.get("proof_digest")
    )
    reproduction_ok = (
        nonempty(independent_reproduction, ("reproduction_report_ref", "runner_id", "environment_id", "proof_digest"))
        and independent_reproduction.get("result") == "REPRODUCED"
        and independent_reproduction.get("proof_digest") == proof.get("proof_digest")
        and independent_reproduction.get("independent_of_formal_run") is True
        and independent_reproduction.get("runner_id") != formal_verification.get("runner_id")
        and independent_reproduction.get("environment_id") != formal_verification.get("environment_id")
    )
    review_ok = (
        nonempty(expert_review, ("review_report_ref", "reviewer_identity", "review_date", "rationale"))
        and expert_review.get("result") == "APPROVED"
        and expert_review.get("conflict_of_interest_disclosed") is True
        and expert_review.get("statement_and_proof_reviewed") is True
        and expert_review.get("reviewer_independent") is True
    )
    results = {
        "exact_problem_formalization": statement_ok,
        "research_gap_identification": gap_ok,
        "novel_theorem_or_counterexample": bool(statement_ok and gap_ok and contribution_ok),
        "complete_proof_derivation": bool(contribution_ok and proof_ok),
        "formal_verification": bool(proof_ok and formal_ok),
        "independent_reproduction": bool(formal_ok and reproduction_ok),
        "independent_expert_review": bool(statement_ok and proof_ok and review_ok),
    }
    blockers = [gate for gate, passed in results.items() if not passed]
    # A gate result is a readiness assessment of submitted declarations, not
    # an independently authenticated mathematical judgment.
    status = "SOLVED" if not blockers else "NOT_VERIFIED"
    payload = {
        "schema": "imia.millennium.proof-completion-gate/1.0",
        "problem_id": problem_id,
        "gate_results": results,
        "passed_gate_count": sum(results.values()),
        "required_gate_count": len(GATE_IDS),
        "blockers": blockers,
        "status": status,
        "solution_claim": status == "SOLVED",
        "interpretation": (
            "All declared completion gates are satisfied; this is a candidate "
            "proof-completion record, not Clay prize acceptance."
            if status == "SOLVED" else
            "The submitted record does not satisfy every proof-completion gate. "
            "Computational validation alone cannot change this status."
        ),
        "trust_boundary": {
            "evidence_authentication_performed": False,
            "proof_assistant_executed": False,
            "reviewer_identity_authenticated": False,
            "clay_prize_acceptance_determined": False,
            "human_and_external_verification_required": True,
        },
    }
    payload["assessment_sha256"] = _canonical_digest(payload)
    return payload
