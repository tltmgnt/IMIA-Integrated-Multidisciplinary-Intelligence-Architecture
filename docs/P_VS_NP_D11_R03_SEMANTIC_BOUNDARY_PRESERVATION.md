# D11-R03: semantic finite-window one-step correspondence

## Result

PR #941 established conditional semantic preservation at the two finite
boundaries. This increment combines those boundary lemmas with the
strict-interior restriction theorem.

`finiteWindowStep_eq_stepConfig_of_layer_agreement` proves that a
finite-window update agrees with the infinite-tape semantic update at every
cell when:

- the current finite layer is exactly the restriction of the semantic tape;
- both finite boundary cells are designated blank cells;
- the semantic head is separated from each boundary's two-cell neighborhood;
- the window has width at least two.

Interior cells use the exact restriction correspondence. Boundary cells
remain blank on both sides by semantic head-distance stability and the
finite-window boundary lemmas.

## Why this matters

This closes the one-step local correspondence gap across the *entire*
finite window, rather than only its strict interior. It is the candidate
induction step for a multi-layer finite/infinite configuration theorem.

## Scope and remaining obligations

The theorem is conditional on layer agreement and boundary blankness at the
current time. It does not yet prove those invariants for all layers, nor does
it establish a T-step simulation, circuit acceptance correctness, uniform
circuit generation, or polynomial circuit size. No P-vs-NP conclusion is
claimed.
