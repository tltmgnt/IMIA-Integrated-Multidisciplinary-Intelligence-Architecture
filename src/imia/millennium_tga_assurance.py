"""M49: universal Millennium TGA and fail-closed proof/refutation assurance.

This is an orchestration and evidence-classification layer, not a theorem prover.
It deliberately distinguishes the six current research tracks from the solved
Poincare benchmark and never treats bounded experiments as theorem evidence.
"""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import re
from typing import Any

from .millennium import PROBLEMS, get_problem

HEX64 = re.compile(r"^[0-9a-f]{64}$")
POINCARE_ID = "poincare-conjecture"
POINCARE = {
    "id": POINCARE_ID,
    "title": "Poincare Conjecture",
    "official_disposition": "SOLVED_HISTORICALLY",
    "benchmark_only": True,
    "resolution": "Perelman's proof, accepted by the mathematical community; CMI awarded the prize in 2010.",
    "new_solution_claim": False,
}
COMMON_OBLIGATIONS = (
    "official_statement_source_ingested_and_hashed",
    "statement_hypotheses_quantifiers_and_scope_reviewed",
    "formal_statement_semantically_compared_with_official_source",
    "all_lemma_dependencies_closed_without_unapproved_axioms",
    "trusted_checker_and_toolchain_pinned",
    "independent_reproduction_and_adversarial_review_completed",
    "expert_review_and_public_acceptance_recorded",
)


class MillenniumTGAError(ValueError):
    """Invalid problem, obligation, or evidence record."""


def _digest(value: Any, field: str) -> str:
    if not isinstance(value, str) or not HEX64.fullmatch(value):
        raise MillenniumTGAError(f"{field} must be a lowercase SHA-256 digest")
    return value


def _nonempty(value: Any, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise MillenniumTGAError(f"{field} must be non-empty text")
    return value.strip()


def list_millennium_tracks() -> tuple[dict[str, Any], ...]:
    """Return six open research tracks plus the historical Poincare benchmark."""
    tracks = tuple({
        "id": p.id, "title": p.title, "field": p.field,
        "target": p.target, "track_type": "ACTIVE_RESEARCH_TRACK",
        "statement_status": "RESEARCH_PARAPHRASE_NOT_VERBATIM_TRANSCRIPTION",
    } for p in PROBLEMS)
    return tracks + (dict(POINCARE),)


def build_obligation_graph(problem_id: str) -> dict[str, Any]:
    """Build a transparent work graph from existing registered core obligations.

    These are work packages, not a claim that the exact official statement has
    been transcribed or that the list is mathematically complete.
    """
    if problem_id == POINCARE_ID:
        return {
            "problem_id": problem_id, "status": "HISTORICAL_BENCHMARK_ONLY",
            "root": f"{problem_id}:reconstruction",
            "nodes": [{"id": f"{problem_id}:reconstruction",
                       "statement": "Reconstruct and audit the accepted historical proof.",
                       "dependencies": [], "state": "OPEN"}],
            "completeness": "NOT_CERTIFIED",
        }
    problem = get_problem(problem_id)
    root = f"{problem_id}:target"
    nodes = [{
        "id": root, "statement": "Resolve the exact official Millennium target.",
        "dependencies": [f"{problem_id}:core:{i:02d}" for i, _ in enumerate(problem.core_obligations, 1)]
                       + [f"{problem_id}:gate:{i:02d}" for i, _ in enumerate(COMMON_OBLIGATIONS, 1)],
        "state": "OPEN",
    }]
    for i, statement in enumerate(problem.core_obligations, 1):
        nodes.append({"id": f"{problem_id}:core:{i:02d}", "statement": statement,
                      "dependencies": [], "state": "OPEN"})
    for i, statement in enumerate(COMMON_OBLIGATIONS, 1):
        nodes.append({"id": f"{problem_id}:gate:{i:02d}", "statement": statement,
                      "dependencies": [], "state": "OPEN"})
    return {
        "problem_id": problem_id, "root": root, "nodes": nodes,
        "statement_status": "RESEARCH_PARAPHRASE_NOT_VERBATIM_TRANSCRIPTION",
        "completeness": "NOT_CERTIFIED",
        "warning": "Graph completeness and dependency closure do not prove the theorem.",
    }


def analyze_tga(problem_id: str, evidence: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    """Compute structural and evidence gaps without promoting theorem status."""
    graph = build_obligation_graph(problem_id)
    if problem_id == POINCARE_ID:
        return {
            "problem_id": problem_id, "official_disposition": "SOLVED_HISTORICALLY",
            "tga_status": "RECONSTRUCTION_BENCHMARK", "open_obligations": [n["id"] for n in graph["nodes"]],
            "evidence_assessment": [], "solution_claim": False,
        }
    evidence = evidence or []
    if not isinstance(evidence, list):
        raise MillenniumTGAError("evidence must be a list")
    assessments = [classify_evidence(item) for item in evidence]
    nodes = graph["nodes"]
    return {
        "problem_id": problem_id,
        "target": get_problem(problem_id).target,
        "tga_status": "GAP_OPEN",
        "open_obligations": [n["id"] for n in nodes if n["state"] != "CLOSED_BY_REVIEW"],
        "open_obligation_count": len(nodes),
        "evidence_assessment": assessments,
        "statement_status": graph["statement_status"],
        "proof_validity": "NOT_ASSESSED",
        "refutation_validity": "NOT_ASSESSED",
        "solution_claim": False,
        "limitations": [
            "The graph is a work decomposition seeded from registered paraphrases, not a complete formalization.",
            "Evidence classification is not mathematical correctness review.",
            "No proof, refutation, or Millennium resolution is inferred.",
        ],
    }


def classify_evidence(record: dict[str, Any]) -> dict[str, Any]:
    """Classify evidence conservatively; caller labels are not authenticated."""
    if not isinstance(record, dict):
        raise MillenniumTGAError("evidence record must be an object")
    kind = _nonempty(record.get("kind"), "kind").upper()
    evidence_id = _nonempty(record.get("evidence_id"), "evidence_id")
    digest = _digest(record.get("artifact_sha256"), "artifact_sha256")
    if kind in {"BOUNDED_COMPUTATION", "NUMERICAL_SIMULATION", "FINITE_SEARCH", "SURROGATE_MODEL"}:
        return {
            "evidence_id": evidence_id, "artifact_sha256": digest,
            "classification": "COMPUTATIONAL_SUPPORT_ONLY",
            "theorem_proof": False, "theorem_refutation": False,
            "reason": "Finite or numerical output does not establish a universal theorem.",
        }
    if kind == "FORMAL_PROOF":
        required = (
            "official_statement_sha256", "formal_statement_sha256",
            "proof_artifact_sha256", "checker_name", "checker_version",
        )
        for field in required:
            _digest(record.get(field), field) if field.endswith("sha256") else _nonempty(record.get(field), field)
        aligned = record["official_statement_sha256"] == record["formal_statement_sha256"]
        if not aligned:
            classification = "REJECTED_STATEMENT_BINDING_MISMATCH"
        elif record.get("trusted_checker_passed") is not True:
            classification = "UNVERIFIED_PROOF_ARTIFACT"
        elif record.get("unapproved_axioms"):
            classification = "REVIEW_REQUIRED_AXIOM_DEPENDENCIES"
        elif record.get("dependency_closure") is not True:
            classification = "REVIEW_REQUIRED_OPEN_DEPENDENCIES"
        else:
            classification = "PROOF_CANDIDATE_PENDING_INDEPENDENT_REVIEW"
        return {
            "evidence_id": evidence_id, "artifact_sha256": digest,
            "classification": classification, "theorem_proof": False,
            "theorem_refutation": False,
            "reason": "Even a checker-passing artifact requires semantic statement review and independent mathematical scrutiny.",
        }
    if kind == "COUNTEREXAMPLE":
        required = ("official_statement_sha256", "counterexample_sha256", "verification_proof_sha256")
        for field in required:
            _digest(record.get(field), field)
        if record.get("official_hypotheses_satisfied") is not True:
            classification = "REJECTED_HYPOTHESES_NOT_ESTABLISHED"
        elif record.get("violates_target") is not True:
            classification = "REJECTED_TARGET_NOT_VIOLATED"
        elif record.get("trusted_checker_passed") is not True:
            classification = "UNVERIFIED_COUNTEREXAMPLE"
        elif record.get("independent_review_count", 0) < 2:
            classification = "COUNTEREXAMPLE_CANDIDATE_PENDING_INDEPENDENT_REVIEW"
        else:
            classification = "REFUTATION_CANDIDATE_PENDING_COMMUNITY_REVIEW"
        return {
            "evidence_id": evidence_id, "artifact_sha256": digest,
            "classification": classification, "theorem_proof": False,
            "theorem_refutation": False,
            "reason": "A qualifying counterexample must satisfy every official hypothesis and be proved to violate the exact target.",
        }
    if kind == "EQUIVALENCE_PROOF":
        _digest(record.get("forward_direction_sha256"), "forward_direction_sha256")
        _digest(record.get("reverse_direction_sha256"), "reverse_direction_sha256")
        return {
            "evidence_id": evidence_id, "artifact_sha256": digest,
            "classification": "EQUIVALENCE_CANDIDATE_REQUIRES_SEMANTIC_REVIEW",
            "theorem_proof": False, "theorem_refutation": False,
            "reason": "Both directions and exact domain/assumption preservation require independent review.",
        }
    raise MillenniumTGAError(f"unsupported evidence kind: {kind}")


def evaluate_resolution_gate(problem_id: str, *, evidence: list[dict[str, Any]],
                             statement_ingested: bool, semantic_alignment_reviewed: bool,
                             dependencies_closed: bool, independent_reviews: int,
                             community_acceptance_recorded: bool = False) -> dict[str, Any]:
    """Fail-closed resolution gate; returns a candidate state, never a solved flag."""
    if problem_id == POINCARE_ID:
        return {"problem_id": problem_id, "status": "HISTORICALLY_SOLVED",
                "new_resolution_claim": False, "gate_passed": False}
    get_problem(problem_id)
    assessments = [classify_evidence(item) for item in evidence]
    proof_candidates = [x for x in assessments if x["classification"] == "PROOF_CANDIDATE_PENDING_INDEPENDENT_REVIEW"]
    refutation_candidates = [x for x in assessments if x["classification"] == "REFUTATION_CANDIDATE_PENDING_COMMUNITY_REVIEW"]
    controls = {
        "statement_ingested": statement_ingested is True,
        "semantic_alignment_reviewed": semantic_alignment_reviewed is True,
        "dependencies_closed": dependencies_closed is True,
        "two_independent_reviews": isinstance(independent_reviews, int) and independent_reviews >= 2,
        "community_acceptance_recorded": community_acceptance_recorded is True,
    }
    candidate_exists = bool(proof_candidates or refutation_candidates)
    passed = candidate_exists and all(controls.values())
    return {
        "problem_id": problem_id,
        "status": "RESOLUTION_CANDIDATE_REQUIRES_AUTHORITY_REVIEW" if passed else "BLOCKED_GAP_OPEN",
        "gate_passed": passed,
        "controls": controls,
        "proof_candidate_count": len(proof_candidates),
        "refutation_candidate_count": len(refutation_candidates),
        "official_resolution_declared": False,
        "reason": "The software cannot declare a Millennium problem solved; external mathematical and CMI processes remain authoritative.",
    }
