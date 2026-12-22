"""Bind candidate execution evidence to a registry claim without promoting it."""
from imia.g6_candidate_execution import verify_candidate_record
from imia.proof_registry import FormalCheckEvidence, ProofRegistry


def attach_execution(registry: ProofRegistry, record: dict) -> ProofRegistry:
    """Return a new registry with an execution record; never change claim status.

    This checks identity and integrity, not authenticity or semantic equivalence.
    """
    if registry.validate():
        raise ValueError("invalid registry")
    checked = verify_candidate_record(record)
    if not checked["matches"]:
        raise ValueError("execution digest mismatch")
    p = record["payload"]
    claim = next((c for c in registry.claims if c.id == p.get("target_claim_id")), None)
    if claim is None:
        raise ValueError("unknown target claim")
    if claim.statement != p.get("proposition"):
        raise ValueError("claim statement mismatch")
    status = {
        "LEAN_ACCEPTED": "FORMAL_CHECK_PASSED",
        "LEAN_REJECTED": "FORMAL_CHECK_FAILED",
        "TIMEOUT": "FORMAL_CHECK_NOT_RUN",
    }[p["status"]]
    evidence = FormalCheckEvidence(
        id="g6-" + record["sha256"],
        claim_id=claim.id,
        theorem_name=p["theorem_name"],
        formal_check_status=status,
        artifact_sha256=p["source_sha256"],
        record=record,
    )
    existing = next((e for e in registry.formal_checks if e.id == evidence.id), None)
    if existing is not None:
        if existing != evidence:
            raise ValueError("conflicting execution record")
        return registry
    result = ProofRegistry(
        claims=list(registry.claims),
        assumptions=list(registry.assumptions),
        dependencies=list(registry.dependencies),
        formal_checks=[*registry.formal_checks, evidence],
        traceability_reviews=list(registry.traceability_reviews),
    )
    if result.validate():
        raise ValueError("invalid execution evidence")
    return result
