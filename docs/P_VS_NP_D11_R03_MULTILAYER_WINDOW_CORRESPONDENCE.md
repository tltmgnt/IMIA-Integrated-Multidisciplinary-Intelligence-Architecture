# D11-R03: multi-layer finite-window / infinite-tape correspondence

## Result

Adds `iterateFiniteWindow_eq_semantic_restriction`. Starting from an exact
finite restriction of a semantic configuration, it proves equality after
n layers by induction, using the whole-window one-step correspondence at
each transition.

The theorem explicitly requires, for every pre-transition layer:

- both finite-window boundary cells equal the designated blank cell;
- the semantic head remains separated from the left and right boundary
  neighborhoods by the stated margins.

These are proof obligations, not conclusions of this theorem.

## Significance

This is the first multi-layer correspondence result in this sequence. It
turns the local one-step theorem into an n-layer theorem under a clearly
stated invariant. The remaining work is to derive the boundary-blank and
head-clearance obligations from suitable initial conditions and the
semantic trajectory displacement/exterior-blankness results.

## Scope

This does not yet prove unconditional finite-window simulation from an
initial machine configuration, T-step circuit correctness, acceptance-output
equivalence, uniform circuit generation, polynomial circuit size, or P vs NP.
