# Millennium Workspace Proof-Dependency Audit

This adapter applies the structural proof-dependency auditor to each of the six
persistent Millennium research workspaces. It does not infer edges from prose.

## Explicit target mapping

Researchers must add a top-level `target_obligation_ids` list containing the
obligation IDs that directly represent the target theorem. Obligations may
declare `depends_on`, `assumptions`, and `claim_id`. An absent target mapping is
reported as `TARGET_CLAIM_UNMAPPED`; it is never guessed.

## Status translation

`OPEN` and `BLOCKED` remain open; `IN_PROGRESS` and `DISCHARGED_PROPOSED` become
`IN_REVIEW`; `REJECTED` remains rejected. No workspace status maps to `VERIFIED`.
Only independently reviewed evidence in the formal proof pipeline can support
a verified status, and this adapter does not perform that review.

## API

    from imia.millennium_dependency_audit import audit_millennium_workspace
    report = audit_millennium_workspace(workspace)

For the six tracks, call `audit_all_millennium_workspaces(directory)`. Missing
workspace files are returned as `WORKSPACE_NOT_INITIALIZED`.

Every report is non-mutating and forces `proof_complete`, `claim_promoted`, and
`solution_claim` to false. The audit checks metadata structure only; it does not
prove any Millennium problem.
