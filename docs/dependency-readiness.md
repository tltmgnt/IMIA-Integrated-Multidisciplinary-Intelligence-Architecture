# Dependency semantic readiness

Assess the root and its transitive dependencies against the current semantic
review registry. Each reachable obligation requires a supplied original/formal
statement pair and a current accepted review. The original statement must match
the registered obligation. Missing statements, mismatches, stale reviews and
conflicts block readiness. Invalid registries and unknown roots fail closed.

The report lists each reachable obligation once and identifies blockers.
Recompute after changes to the graph, statements or review history. Reports
are snapshots, not durable authorization. This API does not authenticate
reviewers, validate proof evidence, or verify mathematical equivalence.
It does not change obligation states; proof validity remains NOT_ASSESSED.
Execution assessment remains a separate step.
