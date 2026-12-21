# Human-reviewed Lean sublemma verification runner

## Purpose

This stage moves IMIA beyond planning metadata: it executes the pinned Lean
project against a human-reviewed candidate sublemma and preserves a check
record. It remains separate from claim acceptance.

## Invocation

From the repository root:

    python -m imia.lean_sublemma_runner formal/lean/IMIA/Candidate.lean \
      --project-dir formal/lean --theorem IMIA.Candidate.my_sublemma \
      --specification-id SPEC-REVIEWED-001 --human-reviewed \
      --output artifacts/lean-checks/sublemma.json

The source must be inside the pinned Lake project, and a human reviewer must
approve the mathematical specification before execution. The runner rejects
sorry, admit, and axiom tokens, invokes lake env lean without a shell, applies
a timeout, and records the source SHA-256, return code, output, and the axiom
report emitted by Lean's #print axioms command.

## Interpretation

- LEAN_ACCEPTED: Lean accepted the declaration as encoded.
- LEAN_REJECTED: Lean rejected the source.
- TIMEOUT: the check exceeded its configured limit.

A successful compile does not prove that the encoded declaration matches the
intended external mathematical statement. A reviewer must compare the formal
specification with the approved statement and inspect the axiom report and
imported dependencies. The runner does not automatically interpret the axiom
report as a policy verdict.

## Safety and governance

- Never run untrusted model-generated Lean source. Lean elaboration is not a
  security sandbox; source must be reviewed and trusted.
- The runner writes a temporary check file beside the source and removes it
  after execution; it does not modify the reviewed source.
- It does not write the proof registry, promote a claim, or mark a Millennium
  problem solved.
- A verified sublemma is useful only if its relevance to the larger proof is
  independently established.

## Acceptance tests

Tests cover human-review gating, forbidden proof-escape tokens, project path
containment, theorem identifier validation, successful and failed compiler
outcomes, and timeout configuration.
