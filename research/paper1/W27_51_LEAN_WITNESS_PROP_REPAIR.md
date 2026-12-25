# W27.51 — Repair Lean witness/proposition boundary

## Root cause

The Lean build exposed a category error in the complexity interfaces:
Mathlib's TM2Outputs and TM2OutputsInTime are witness-bearing data types
(in Type), not propositions (in Prop). They cannot be the direct result
type of theorem declarations, nor can functions returning them be used
directly where a proposition is required.

## Repair

- Keep the time-bounded-to-unbounded output conversion as a definition,
  since it returns witness data.
- Lift output witnesses into propositions with Nonempty for universal
  correctness and runtime predicates.
- Keep pointwise execution witnesses data-valued and expose proposition-
  level forms with Nonempty.
- Simplify terminal option states explicitly.
- Prove rejection/non-membership by contradiction using the exact iff.

## Scope

This is a source-level repair proposal; CI must verify the actual Lean build.
It does not construct a nontrivial decider, define NP certificate verification,
or resolve P vs NP. No bounded computation is accepted as proof.
