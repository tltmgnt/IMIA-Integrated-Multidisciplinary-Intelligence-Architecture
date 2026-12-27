# D11-R03: finite-window boundary stability

## Result

This increment adds two Lean lemmas for the synchronous finite-window
transition:

- the left boundary output remains blank when the designated padding cell,
  boundary center, and first in-window neighbor are head-free;
- the right boundary output remains blank under the symmetric hypotheses.

The proofs reduce the boundary update to the existing three-cell
head-free local stability theorem.

## Why this matters

The strict-interior restriction theorem already identifies finite-window
updates with infinite-tape semantic updates away from the boundary. A
layer-by-layer correspondence also needs to control the two boundary
outputs, because the finite transition supplies designated blank padding
outside the window. These lemmas isolate that boundary obligation.

## Scope

These are one-step boundary preservation facts. They do not yet prove that
the boundary cells remain blank over an entire trajectory, nor do they
establish full finite-window/infinite-tape configuration equality, circuit
correctness, uniformity, polynomial circuit size, or any P-vs-NP result.
