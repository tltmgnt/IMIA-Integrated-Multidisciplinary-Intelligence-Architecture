# Transactional bounded obligation discharge

Use `imia.transactional_discharge.transition` with the same SQLite database used by Lean execution. Without a reviewer it reconciles the stored state; with a nonempty reviewer and the latest matching successful execution fingerprint it records discharge. The discovery report, certificate and export are checked first. The latest execution is checked again under a SQLite write transaction. State changes and audit events commit together.

States: OPEN → DISCHARGED → REOPENED. A different execution fingerprint (including a later successful run) requires a new review. A failed run reopens on the next successful reconciliation. A rejected transition rolls back; call reconciliation without a reviewer to persist reopening. History is available via `history`.

## Boundaries

This is a new opt-in registry for bounded coefficient-list equality, not a replacement for all existing registries. Direct writes to older review registries remain possible and do not constitute discharge here. No background invalidation is performed; consumers must reconcile before relying on a state. The database and local Lean executable are trusted; digests detect accidental changes, not malicious rewriting. Reviewer identity is not authenticated. Tests mock Lean and do not establish actual Lean execution. No Millennium Prize Problem solution is established.
