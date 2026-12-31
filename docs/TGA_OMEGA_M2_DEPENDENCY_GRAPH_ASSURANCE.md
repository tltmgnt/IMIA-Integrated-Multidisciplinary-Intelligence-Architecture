# TGA-Ω M2.3 — Transformation dependency-graph assurance

## Purpose

M2.3 validates dependencies between digest-bound transformation plans. It
provides deterministic planning diagnostics; it is not an executor, scheduler,
authorization service, evidence verifier, or gap-closure authority.

## Contract

`assess_transformation_dependencies(plans)` accepts a sequence of
transformation-plan mappings conforming to
`imia.tga.transformation-plan.v1`.

- Dependency edges point from a plan to its prerequisites.
- Unknown prerequisites, malformed/duplicate plan IDs, invalid plan contracts,
  and directed cycles fail closed.
- Cycle membership is reported separately from downstream blocked plans.
- A deterministic Kahn topological sort uses lexical tie-breaking.
- An order is exposed only if the entire supplied graph is valid.
- A blocked prerequisite propagates BLOCKED status transitively to dependents.

## Assurance boundaries

`READY` means only that the supplied contracts and graph are structurally
complete and acyclic. It does not prove that prerequisites have completed,
that evidence is authentic or true, that the transformation is safe, or that
any research gap is resolved.

The report always retains:

- execution: `NOT_AUTHORIZED`
- authorization: `NOT_REQUESTED`
- gap_closure: `NOT_AUTHORIZED`

No existing TIC planner, TGA recursion, GSI, TECT lifecycle, or execution
receipt path is changed. This increment introduces no executor or approval
callback.

## Validation

Focused tests are provided for linear, branching, diamond, deterministic
tie-breaking, missing dependencies, cycles, self-cycles, transitive blocking,
malformed inputs, empty graphs, and authority boundaries. Hosted CI and
independent review must be inspected on the exact PR head before acceptance.
