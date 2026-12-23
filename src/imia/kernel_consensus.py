"""Multi-environment kernel consensus and axiom-set reconciliation.

This layer consumes independently collected run records. It does not execute
Lean, provision runners, or cryptographically attest runner isolation.
"""
from __future__ import annotations

import json
from hashlib import sha256
from typing import Any, Mapping, Sequence

from imia.proof_registry import KernelConsensusEvidence, ProofRegistry


def _hash(value: Any) -> str:
    raw = json.dumps(value, sort_keys=True, separators=(",", ":"),
                     ensure_ascii=False, allow_nan=False).encode("utf-8")
    return sha256(raw).hexdigest()


def _normalize_axioms(record: Mapping[str, Any]) -> tuple[str, ...] | None:
    audit = record.get("axiom_audit")
    if not isinstance(audit, Mapping) or audit.get("status") != "AXIOM_AUDIT_COMPLETE":
        return None
    values = audit.get("axioms")
    if not isinstance(values, list) or any(not isinstance(x, str) or not x.strip() for x in values):
        return None
    return tuple(sorted(set(values)))


def _normalize_dependencies(record: Mapping[str, Any]) -> str | None:
    items = record.get("dependencies")
    if not isinstance(items, list):
        return None
    normalized = []
    for item in items:
        if not isinstance(item, Mapping):
            return None
        path, digest = item.get("path"), item.get("sha256")
        if not isinstance(path, str) or not isinstance(digest, str) or len(digest) != 64:
            return None
        normalized.append({"path": path, "sha256": digest.lower()})
    return _hash(sorted(normalized, key=lambda x: (x["path"], x["sha256"])))


def _run_view(record: Mapping[str, Any]) -> dict[str, Any]:
    execution = record.get("execution", {})
    lean = record.get("toolchain_inventory", {}).get("lean", {})
    audit = record.get("axiom_audit", {})
    return {
        "environment_id": record.get("environment_id"),
        "source_sha256": record.get("source_sha256"),
        "formal_check_status": execution.get("formal_check_status") if isinstance(execution, Mapping) else None,
        "lean_version": lean.get("version") if isinstance(lean, Mapping) else None,
        "dependency_manifest_sha256": _normalize_dependencies(record),
        "axiom_audit_status": audit.get("status") if isinstance(audit, Mapping) else None,
        "axioms": _normalize_axioms(record),
        "axiom_audit_sha256": audit.get("audit_sha256") if isinstance(audit, Mapping) else None,
    }


def reconcile_kernel_consensus(
    runs: Sequence[Mapping[str, Any]], *, minimum_environments: int = 3
) -> dict[str, Any]:
    """Reconcile N environment records; missing evidence never counts as agreement."""
    if minimum_environments < 2:
        raise ValueError("minimum_environments must be at least 2")
    if len(runs) < minimum_environments:
        raise ValueError("insufficient environment records for requested quorum")
    views = [_run_view(item) for item in runs]
    ids = [item["environment_id"] for item in views]
    if any(not isinstance(x, str) or not x.strip() for x in ids):
        raise ValueError("every run must identify its environment")
    if len(ids) != len(set(ids)):
        raise ValueError("environment identifiers must be unique")

    required_fields = ("source_sha256", "formal_check_status", "lean_version",
                       "dependency_manifest_sha256", "axioms", "axiom_audit_sha256")
    complete = all(
        all(view.get(key) not in (None, "") for key in required_fields if key != "axioms")
        and view.get("axioms") is not None
        for view in views
    )
    source_match = complete and len({v["source_sha256"] for v in views}) == 1
    lean_match = complete and len({v["lean_version"] for v in views}) == 1
    dependency_match = complete and len({v["dependency_manifest_sha256"] for v in views}) == 1
    compiler_pass = complete and all(v["formal_check_status"] == "FORMAL_CHECK_PASSED" for v in views)
    axiom_sets = [v["axioms"] for v in views if v["axioms"] is not None]
    axiom_match = complete and len(axiom_sets) == len(views) and len(set(axiom_sets)) == 1
    if not complete:
        status = "CONSENSUS_INCOMPLETE"
    elif not source_match:
        status = "SOURCE_DISAGREEMENT"
    elif not dependency_match or not lean_match:
        status = "ENVIRONMENT_DRIFT"
    elif not compiler_pass:
        status = "KERNEL_CHECK_DISAGREEMENT"
    elif not axiom_match:
        status = "AXIOM_SET_DISAGREEMENT"
    else:
        status = "KERNEL_CONSENSUS_MATCH"

    union = sorted({axiom for group in axiom_sets for axiom in group})
    intersection = sorted(set.intersection(*(set(group) for group in axiom_sets))) if axiom_sets else []
    per_env = {view["environment_id"]: list(view["axioms"] or ()) for view in views}
    result = {
        "schema_version": "1.0",
        "status": status,
        "quorum": {"required": minimum_environments, "received": len(views), "satisfied": len(views) >= minimum_environments},
        "environment_ids": sorted(ids),
        "environment_records": [
            {**view, "axioms": list(view["axioms"]) if view["axioms"] is not None else None}
            for view in sorted(views, key=lambda x: x["environment_id"])
        ],
        "consensus_checks": {
            "source_match": source_match,
            "lean_version_match": lean_match,
            "dependency_manifest_match": dependency_match,
            "all_kernel_checks_passed": compiler_pass,
            "axiom_sets_match": axiom_match,
        },
        "axiom_reconciliation": {
            "union": union,
            "intersection": intersection,
            "per_environment": per_env,
            "symmetric_difference": sorted(set(union) - set(intersection)),
        },
        "assurance_boundary": {
            "runner_identity_cryptographically_attested": False,
            "environment_isolation_attested": False,
            "axiom_policy_soundness_established": False,
            "theorem_statement_fidelity_established": False,
            "scientific_claim_accepted": False,
            "tect_x_automatic_promotion": False,
        },
    }
    result["consensus_sha256"] = _hash(result)
    return result


def register_kernel_consensus(
    registry: ProofRegistry, *, evidence_id: str, consensus: Mapping[str, Any]
) -> ProofRegistry:
    """Persist consensus evidence without altering claims or formal-check state."""
    if not isinstance(registry, ProofRegistry):
        raise TypeError("registry must be a ProofRegistry")
    errors = registry.validate()
    if errors:
        raise ValueError("proof registry must validate: " + "; ".join(errors))
    if not evidence_id.strip():
        raise ValueError("evidence_id must be non-empty")
    if any(item.id == evidence_id for item in registry.kernel_consensus):
        raise ValueError(f"duplicate kernel-consensus id: {evidence_id}")
    allowed = {"KERNEL_CONSENSUS_MATCH", "CONSENSUS_INCOMPLETE", "SOURCE_DISAGREEMENT",
               "ENVIRONMENT_DRIFT", "KERNEL_CHECK_DISAGREEMENT", "AXIOM_SET_DISAGREEMENT"}
    status = consensus.get("status")
    if status not in allowed:
        raise ValueError("invalid kernel-consensus status")
    ids = consensus.get("environment_ids")
    if not isinstance(ids, list) or len(ids) < 2 or len(ids) != len(set(ids)):
        raise ValueError("consensus must contain at least two distinct environments")
    source_hashes = {item.get("source_sha256") for item in consensus.get("environment_records", [])}
    source_hash = next(iter(source_hashes)) if len(source_hashes) == 1 else ""
    digest = consensus.get("consensus_sha256")
    for value in (source_hash, digest):
        if not isinstance(value, str) or len(value) != 64 or any(c not in "0123456789abcdef" for c in value.lower()):
            raise ValueError("consensus evidence requires valid SHA-256 digests")
    item = KernelConsensusEvidence(
        id=evidence_id, status=status, environment_ids=tuple(sorted(ids)),
        source_sha256=source_hash, consensus_sha256=digest, record=dict(consensus),
    )
    updated = ProofRegistry(
        claims=list(registry.claims), assumptions=list(registry.assumptions),
        dependencies=list(registry.dependencies), formal_checks=list(registry.formal_checks),
        traceability_reviews=list(registry.traceability_reviews),
        axiom_audits=list(registry.axiom_audits),
        independent_reproductions=list(registry.independent_reproductions),
        kernel_consensus=list(registry.kernel_consensus) + [item],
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
        raise ValueError("kernel consensus failed registry validation: " + "; ".join(final_errors))
    return updated
