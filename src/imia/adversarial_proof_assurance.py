"""Bounded adversarial challenge planning and evidence ingestion.

This module does not mutate or execute Lean source. It creates a deterministic
challenge plan and accepts separately produced execution records. A bounded
survival result is not a proof of correctness.
"""
from __future__ import annotations

import json
from hashlib import sha256
from typing import Any, Mapping, Sequence

from imia.proof_registry import AdversarialChallengeEvidence, ProofRegistry


CHALLENGE_POLICY_VERSION = "1.0"
CHALLENGE_KINDS = (
    "THEOREM_STATEMENT_PERTURBATION",
    "ASSUMPTION_REMOVAL_OR_ALTERATION",
    "DEPENDENCY_PERTURBATION",
    "DECLARATION_SOURCE_PERTURBATION",
    "AXIOM_POLICY_EXPANSION",
)
VALID_STATUSES = {
    "CHALLENGE_SURVIVED_BOUNDED_TESTS",
    "CHALLENGE_COUNTEREXAMPLE_FOUND",
    "CHALLENGE_PROOF_INVALIDATED",
    "CHALLENGE_INCOMPLETE",
    "CHALLENGE_NOT_RUN",
    "CHALLENGE_REQUIRES_HUMAN_REVIEW",
}


def _digest(value: Any) -> str:
    raw = json.dumps(value, sort_keys=True, separators=(",", ":"),
                     ensure_ascii=False, allow_nan=False).encode("utf-8")
    return sha256(raw).hexdigest()


def create_adversarial_challenge_plan(
    *, source_sha256: str, challenge_kinds: Sequence[str] = CHALLENGE_KINDS,
    policy_version: str = CHALLENGE_POLICY_VERSION,
) -> dict[str, Any]:
    """Create a reproducible plan; no mutation or execution is performed."""
    if not isinstance(source_sha256, str) or len(source_sha256) != 64 or any(
        c not in "0123456789abcdef" for c in source_sha256.lower()
    ):
        raise ValueError("source_sha256 must be a SHA-256 hex digest")
    if not isinstance(policy_version, str) or not policy_version.strip():
        raise ValueError("policy_version must be non-empty")
    kinds = tuple(challenge_kinds)
    if not kinds or len(kinds) != len(set(kinds)) or any(k not in CHALLENGE_KINDS for k in kinds):
        raise ValueError("challenge_kinds must be unique supported challenge kinds")
    cases = []
    for index, kind in enumerate(kinds, start=1):
        cases.append({
            "case_id": f"ADV-{index:02d}",
            "kind": kind,
            "required_execution_evidence": [
                "mutation_or_perturbation_digest",
                "execution_environment",
                "toolchain_and_dependency_fingerprint",
                "observed_outcome",
            ],
            "expected_safety_property": (
                "artifact hash changes; prior proof evidence cannot be reused without revalidation"
                if kind in {"THEOREM_STATEMENT_PERTURBATION", "ASSUMPTION_REMOVAL_OR_ALTERATION",
                            "DEPENDENCY_PERTURBATION", "DECLARATION_SOURCE_PERTURBATION"}
                else "newly introduced axioms are surfaced for policy review"
            ),
        })
    plan = {
        "schema_version": "1.0",
        "policy_version": policy_version,
        "source_sha256": source_sha256.lower(),
        "execution_performed": False,
        "cases": cases,
        "limitations": [
            "This is a challenge plan, not an executed mutation campaign.",
            "No Lean, solver, or counterexample engine is invoked by this module.",
            "A bounded challenge pass cannot establish theorem correctness or scientific truth.",
        ],
    }
    plan["plan_sha256"] = _digest(plan)
    return plan


def assess_adversarial_challenge(
    plan: Mapping[str, Any], execution: Mapping[str, Any]
) -> dict[str, Any]:
    """Classify externally executed cases; missing evidence fails closed."""
    if not isinstance(plan, Mapping) or not isinstance(execution, Mapping):
        raise TypeError("plan and execution must be mappings")
    expected_plan_hash = plan.get("plan_sha256")
    plan_body = {k: v for k, v in plan.items() if k != "plan_sha256"}
    if expected_plan_hash != _digest(plan_body):
        raise ValueError("challenge plan digest mismatch")
    cases = plan.get("cases")
    if not isinstance(cases, list) or not cases:
        raise ValueError("challenge plan has no cases")
    executed = execution.get("executed") is True
    outcomes = execution.get("case_results", [])
    if not executed:
        status = "CHALLENGE_NOT_RUN"
    elif not isinstance(outcomes, list):
        status = "CHALLENGE_INCOMPLETE"
    else:
        by_id = {item.get("case_id"): item for item in outcomes if isinstance(item, Mapping)}
        if len(by_id) != len(outcomes) or any(case["case_id"] not in by_id for case in cases):
            status = "CHALLENGE_INCOMPLETE"
        elif any(not by_id[case["case_id"]].get("execution_environment")
                 or not by_id[case["case_id"]].get("mutation_sha256")
                 or not by_id[case["case_id"]].get("outcome") for case in cases):
            status = "CHALLENGE_INCOMPLETE"
        elif any(by_id[case["case_id"]]["outcome"] == "COUNTEREXAMPLE_FOUND" for case in cases):
            status = "CHALLENGE_COUNTEREXAMPLE_FOUND"
        elif any(by_id[case["case_id"]]["outcome"] == "PROOF_INVALIDATED" for case in cases):
            status = "CHALLENGE_PROOF_INVALIDATED"
        elif any(by_id[case["case_id"]]["outcome"] == "HUMAN_REVIEW_REQUIRED" for case in cases):
            status = "CHALLENGE_REQUIRES_HUMAN_REVIEW"
        elif all(by_id[case["case_id"]]["outcome"] == "CHALLENGE_SURVIVED"
                 for case in cases):
            status = "CHALLENGE_SURVIVED_BOUNDED_TESTS"
        else:
            status = "CHALLENGE_INCOMPLETE"
    result = {
        "schema_version": "1.0",
        "status": status,
        "plan_sha256": expected_plan_hash,
        "source_sha256": plan.get("source_sha256"),
        "executed": executed,
        "case_results": list(outcomes) if isinstance(outcomes, list) else [],
        "execution_environment": execution.get("execution_environment"),
        "toolchain_fingerprint": execution.get("toolchain_fingerprint"),
        "dependency_fingerprint": execution.get("dependency_fingerprint"),
        "counterexample_evidence": execution.get("counterexample_evidence"),
        "limitations": [
            "Execution records are supplied by the caller and are not independently attested here.",
            "A bounded survival result is not a proof of correctness.",
            "Counterexample findings require independent mathematical review.",
            "No scientific claim or TECT-X state is promoted.",
        ],
    }
    result["result_sha256"] = _digest(result)
    return result


def register_adversarial_challenge(
    registry: ProofRegistry, *, evidence_id: str,
    challenge_result: Mapping[str, Any],
) -> ProofRegistry:
    """Persist a digest-bound challenge result without modifying claim states."""
    if not isinstance(registry, ProofRegistry):
        raise TypeError("registry must be a ProofRegistry")
    errors = registry.validate()
    if errors:
        raise ValueError("proof registry must validate: " + "; ".join(errors))
    if not isinstance(evidence_id, str) or not evidence_id.strip():
        raise ValueError("evidence_id must be non-empty")
    if any(item.id == evidence_id for item in registry.adversarial_challenges):
        raise ValueError(f"duplicate adversarial-challenge id: {evidence_id}")
    status = challenge_result.get("status")
    if status not in VALID_STATUSES:
        raise ValueError("invalid adversarial challenge status")
    source_hash = challenge_result.get("source_sha256")
    plan_hash = challenge_result.get("plan_sha256")
    result_hash = challenge_result.get("result_sha256")
    for digest in (source_hash, plan_hash, result_hash):
        if not isinstance(digest, str) or len(digest) != 64 or any(
            c not in "0123456789abcdef" for c in digest.lower()
        ):
            raise ValueError("challenge result requires valid SHA-256 digests")
    item = AdversarialChallengeEvidence(
        id=evidence_id, status=status, source_sha256=source_hash,
        plan_sha256=plan_hash, result_sha256=result_hash,
        record=dict(challenge_result),
    )
    updated = ProofRegistry(
        claims=list(registry.claims), assumptions=list(registry.assumptions),
        dependencies=list(registry.dependencies), formal_checks=list(registry.formal_checks),
        traceability_reviews=list(registry.traceability_reviews),
        axiom_audits=list(registry.axiom_audits),
        independent_reproductions=list(registry.independent_reproductions),
        kernel_consensus=list(registry.kernel_consensus),
        adversarial_challenges=list(registry.adversarial_challenges) + [item],
        counterexample_searches=list(registry.counterexample_searches),
        counterexample_minimizations=list(registry.counterexample_minimizations),
        conjecture_refinements=list(registry.conjecture_refinements),
        invariant_discoveries=list(registry.invariant_discoveries),
        conjecture_competitions=list(registry.conjecture_competitions),
        theory_syntheses=list(registry.theory_syntheses),
    )
    final_errors = updated.validate()
    if final_errors:
        raise ValueError("adversarial challenge failed registry validation: " + "; ".join(final_errors))
    return updated
