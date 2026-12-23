"""Independent, two-environment reproduction of Lean proof assurance records.

This module compares evidence produced by separately identified environments.
It does not itself provision environments or claim OS-level isolation: callers
must supply independently obtained run records and trustworthy environment IDs.
"""
from __future__ import annotations

import json
from hashlib import sha256
from typing import Any, Mapping

from imia.proof_registry import IndependentReproductionEvidence, ProofRegistry


def _digest(value: Any) -> str:
    return sha256(json.dumps(value, sort_keys=True, separators=(",", ":"),
                             ensure_ascii=False, allow_nan=False).encode("utf-8")).hexdigest()


def _dependency_fingerprint(record: Mapping[str, Any]) -> str:
    dependencies = record.get("dependencies")
    if not isinstance(dependencies, list):
        return ""
    normalized = []
    for item in dependencies:
        if not isinstance(item, Mapping) or not item.get("sha256"):
            return ""
        normalized.append({"path": str(item.get("path", "")), "sha256": item["sha256"]})
    return _digest(sorted(normalized, key=lambda x: (x["path"], x["sha256"])))


def compare_independent_runs(
    primary: Mapping[str, Any],
    independent: Mapping[str, Any],
    *,
    primary_environment_id: str,
    independent_environment_id: str,
) -> dict[str, Any]:
    """Compare two separately produced Lean execution records fail-closed."""
    if not primary_environment_id.strip() or not independent_environment_id.strip():
        raise ValueError("both environment identifiers must be non-empty")
    if primary_environment_id == independent_environment_id:
        raise ValueError("independent reproduction requires two distinct environment identifiers")

    def extract(record: Mapping[str, Any]) -> dict[str, Any]:
        execution = record.get("execution", {})
        toolchain = record.get("toolchain_inventory", {}).get("lean", {})
        return {
            "source_sha256": record.get("source_sha256"),
            "formal_check_status": execution.get("formal_check_status"),
            "lean_version": toolchain.get("version"),
            "dependencies_sha256": _dependency_fingerprint(record),
            "repository_commit": execution.get("repository_commit"),
        }

    left, right = extract(primary), extract(independent)
    source_hash = left["source_sha256"] if isinstance(left["source_sha256"], str) else ""
    required = ("source_sha256", "formal_check_status", "lean_version", "dependencies_sha256")
    if any(not left[key] or not right[key] for key in required):
        status = "TOOLCHAIN_UNAVAILABLE" if not left["lean_version"] or not right["lean_version"] else "REPRODUCTION_INCOMPLETE"
    elif left["source_sha256"] != right["source_sha256"]:
        status = "REPRODUCTION_MISMATCH"
    elif left["dependencies_sha256"] != right["dependencies_sha256"]:
        status = "DEPENDENCY_ENVIRONMENT_MISMATCH"
    elif left["lean_version"] != right["lean_version"]:
        status = "DEPENDENCY_ENVIRONMENT_MISMATCH"
    elif left["formal_check_status"] != "FORMAL_CHECK_PASSED" or right["formal_check_status"] != "FORMAL_CHECK_PASSED":
        status = "REPRODUCTION_MISMATCH"
    else:
        status = "INDEPENDENT_REPRODUCTION_MATCH"

    comparison = {
        "schema_version": "1.0",
        "status": status,
        "primary_environment_id": primary_environment_id,
        "independent_environment_id": independent_environment_id,
        "primary": left,
        "independent": right,
        "comparisons": {
            "source_match": bool(left["source_sha256"] and left["source_sha256"] == right["source_sha256"]),
            "dependency_manifest_match": bool(left["dependencies_sha256"] and left["dependencies_sha256"] == right["dependencies_sha256"]),
            "lean_version_match": bool(left["lean_version"] and left["lean_version"] == right["lean_version"]),
            "both_formal_checks_passed": left["formal_check_status"] == right["formal_check_status"] == "FORMAL_CHECK_PASSED",
            "repository_commit_match": left["repository_commit"] == right["repository_commit"],
        },
        "assurance_boundary": {
            "distinct_environment_ids_are_caller_asserted": True,
            "environment_isolation_independently_attested": False,
            "axiom_audit_comparison_included": False,
            "scientific_claim_accepted": False,
            "tect_x_automatic_promotion": False,
        },
    }
    comparison["comparison_sha256"] = _digest(comparison)
    return comparison


def register_independent_reproduction(
    registry: ProofRegistry,
    *,
    evidence_id: str,
    comparison: Mapping[str, Any],
) -> ProofRegistry:
    """Persist a comparison in ProofRegistry without promoting the linked claim."""
    if not isinstance(registry, ProofRegistry):
        raise TypeError("registry must be a ProofRegistry")
    errors = registry.validate()
    if errors:
        raise ValueError("proof registry must validate: " + "; ".join(errors))
    if not evidence_id.strip():
        raise ValueError("evidence_id must be non-empty")
    if any(item.id == evidence_id for item in registry.independent_reproductions):
        raise ValueError(f"duplicate independent-reproduction id: {evidence_id}")
    status = comparison.get("status")
    allowed = {
        "INDEPENDENT_REPRODUCTION_MATCH", "REPRODUCTION_MISMATCH",
        "DEPENDENCY_ENVIRONMENT_MISMATCH", "REPRODUCTION_INCOMPLETE",
        "TOOLCHAIN_UNAVAILABLE",
    }
    if status not in allowed:
        raise ValueError("comparison has an invalid reproduction status")
    primary_id = str(comparison.get("primary_environment_id", ""))
    independent_id = str(comparison.get("independent_environment_id", ""))
    if not primary_id or not independent_id or primary_id == independent_id:
        raise ValueError("comparison must identify two distinct environments")
    source_hash = str(comparison.get("primary", {}).get("source_sha256", ""))
    comparison_hash = str(comparison.get("comparison_sha256", ""))
    for digest in (source_hash, comparison_hash):
        if len(digest) != 64 or any(ch not in "0123456789abcdef" for ch in digest.lower()):
            raise ValueError("comparison and source must contain SHA-256 digests")
    item = IndependentReproductionEvidence(
        id=evidence_id, primary_environment_id=primary_id,
        independent_environment_id=independent_id, status=status,
        source_sha256=source_hash, comparison_sha256=comparison_hash,
        record=dict(comparison),
    )
    updated = ProofRegistry(
        claims=list(registry.claims), assumptions=list(registry.assumptions),
        dependencies=list(registry.dependencies), formal_checks=list(registry.formal_checks),
        traceability_reviews=list(registry.traceability_reviews),
        axiom_audits=list(registry.axiom_audits),
        independent_reproductions=list(registry.independent_reproductions) + [item],
        kernel_consensus=list(registry.kernel_consensus),
        adversarial_challenges=list(registry.adversarial_challenges),
        counterexample_searches=list(registry.counterexample_searches),
        counterexample_minimizations=list(registry.counterexample_minimizations),
        conjecture_refinements=list(registry.conjecture_refinements),
        invariant_discoveries=list(registry.invariant_discoveries),
        conjecture_competitions=list(registry.conjecture_competitions),
        theory_syntheses=list(registry.theory_syntheses),
    )
    final_errors = updated.validate()
    if final_errors:
        raise ValueError("independent reproduction failed registry validation: " + "; ".join(final_errors))
    return updated
