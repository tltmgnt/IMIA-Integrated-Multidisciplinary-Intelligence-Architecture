# W27.51 — Repair Lean witness/proposition boundary

## Root cause confirmed by CI

The canonical-coefficients workflow ran the pinned Lean toolchain and exposed three errors in `BinaryDecision.lean` and one in `FinTM2Execution.lean`.

- A rejection proof attempted to introduce a binder after case-splitting had already reduced the goal to reflexive equality.
- A `Sigma` field was incorrectly made proposition-valued using `Nonempty`; dependent-pair data requires a Type-valued second component.
- The halted-step simplification unfolded the finite-machine step projection, so the hypothesis needed to be normalized to the same underlying `TM2.step` expression.

## Repair

- Keep `BinaryP` proposition-valued with `Nonempty`.
- Keep concrete time-bounded output witnesses in `Type`, and package them in the dependent pair without wrapping them in `Nonempty`.
- Close the false-decision branch by reflexivity after case analysis; retain the exact iff-based contradiction in the true branch.
- Normalize the halted-step hypothesis to the underlying `Turing.TM2.step tm.m c` expression before simplifying the option default.

## Validation and scope

The prior CI run passed the general CI, ResearchOS assurance, replay, equivalence, identity-obligation, and six-problem packet checks, but the canonical-coefficients workflow failed during the complete Lean build. This commit addresses the exact reported Lean errors; the new exact-head CI run is the validation gate.

This module does not construct a nontrivial decider, define NP certificate verification, prove P vs NP, or resolve any Millennium problem. No bounded computation is accepted as proof.
