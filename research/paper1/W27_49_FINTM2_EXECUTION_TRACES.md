# W27.49 — FinTM2 execution traces and exact halting-time semantics

## Implementation

This change explicitly uses Mathlib's existing finite bundled TM2 model
(`Turing.FinTM2`) rather than claiming a new machine formalism.

It adds:
- `finTM2Advance`: one transition, with terminal configurations held fixed;
- `finTM2RunN`: the configuration after exactly n transition opportunities;
- `FinTM2HaltsAt` and `FinTM2HaltsWithin`;
- a trace-composition theorem for arbitrary split points;
- stability after halting;
- a bridge from Mathlib's time-bounded output witness to its unbounded
  output-correctness witness;
- separate predicates for output correctness, a uniform runtime bound,
  and their conjunction.

## Mathematical distinction

A time-bounded output witness contains both the machine's output behavior
and a time upper bound. The unbounded output witness preserves the behavior
but forgets the bound. Conversely, a polynomial runtime claim needs an
additional proof that one fixed bound works for every encoded input and that
the bound is polynomial. This module does not yet prove that last property
for any nontrivial machine.

The iterator composition theorem is a theorem about the defined deterministic
transition semantics, not evidence from finite test runs. The bounded-halting
predicate is a semantic definition and is not accepted as an unrestricted
termination or complexity proof.

## Dependencies and non-claims

Uses Mathlib's `Turing.FinTM2`, `TM2OutputsInTime`, and
`TM2Outputs`. Does not formalize a universal machine, binary Gödel encoding,
certificate verification, Cook–Levin, P/NP separation, or any Millennium
problem. It does not instantiate W27.48's generic `ProgramCostModel`
with a sequential-composition machine compiler yet; that remains a distinct
proof obligation.
