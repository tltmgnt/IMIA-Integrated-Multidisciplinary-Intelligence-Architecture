# Mathematical Proof-Dependency Auditor

The imia.proof_dependency_auditor module performs a deterministic structural
audit of a caller-supplied proof-obligation graph.

## Input

A JSON-compatible manifest uses schema imia.proof-obligations.v1:
- target_claim_id: claim whose proof route is being audited.
- obligations: records with unique id, claim_id, depends_on, status and optional assumptions.
- An edge A -> B means obligation A requires obligation B.

## Checks

- Duplicate obligation IDs and dependency edges.
- Missing dependency references and missing target-claim mapping.
- Dependency cycles, using iterative cycle-safe traversal.
- Obligations reachable from target-claim roots and disconnected records.
- Unresolved reachable obligations and declared assumption inventory.
- Deterministic output ordering for reproducible review artifacts.

## Run

    from imia.proof_dependency_auditor import audit_proof_dependencies
    report = audit_proof_dependencies(manifest)

## Trust boundary

This module validates metadata and graph structure only. It does not parse
mathematical prose, establish that a claim mapping is semantically correct,
authenticate a VERIFIED status, inspect Lean imports or axioms, or prove any
theorem. The report always sets proof_complete and claim_promoted to false
and does not mutate the proof registry. Lean declaration/assumption inspection
remains a separate verification stage.
