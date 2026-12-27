# D11-R03: initial-clearance finite-window correspondence

## Objective

Strengthen the conditional multi-layer theorem by deriving its per-layer
boundary blankness and head-clearance obligations from initial conditions.

## Formal result

`iterateFiniteWindow_eq_semantic_restriction_of_initial_clearance` tracks
three invariants together:

1. exact agreement between each finite layer and the restriction of the
   corresponding infinite semantic configuration;
2. blankness of the left finite-window boundary cell;
3. blankness of the right finite-window boundary cell.

The induction uses semantic head displacement to preserve a strict margin
between the head and each boundary neighborhood. The one-step semantic
correspondence theorem then advances layer agreement; the finite boundary
stability lemmas advance boundary blankness.

## Assumptions and scope

- Initial finite layer equals the restriction of the semantic configuration.
- Both initial finite-window boundary cells equal the designated blank cell.
- The initial semantic head has clearance margins sized for the full horizon.
- The designated blank cell has no head.
- The finite window has at least three cells.

This is a finite-horizon semantic simulation result under explicit initial
clearance. It does not establish a polynomial bound on the required window
width, circuit size, or uniform circuit generation. It does not establish
Turing-machine acceptance equivalence for the circuit construction, and it
does not prove P = NP or P ≠ NP.

## Verification status

Pending CI and real Lean replay on the pull request's exact final head.
