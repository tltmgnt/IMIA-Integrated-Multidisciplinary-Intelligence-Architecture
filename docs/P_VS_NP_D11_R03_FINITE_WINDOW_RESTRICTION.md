# D11-R03: finite-window restriction correspondence

## Result

`SingleTapeFiniteWindowRestriction.lean` defines `finiteWindowSlice`,
the restriction of an integer-indexed infinite-tape configuration to a
finite window with a chosen leftmost coordinate.

The theorem `finiteWindowStep_slice_eq_stepConfig` proves that, at every
strict interior position, updating this exact restriction with the
finite-window local rule gives exactly the infinite-tape `stepConfig`
value at the corresponding integer coordinate. The proof uses the existing
interior-neighborhood theorem and explicit coordinate arithmetic.

The theorem
`finiteWindowStep_slice_eq_stepConfig_of_any_blank` makes explicit that
strict-interior updates are independent of the designated boundary-padding
cell.

## Scope

This is a one-layer, strict-interior restriction theorem. It does not yet
show that a chosen finite interval is safe for an entire T-step run. In
particular, it does not prove that boundary cells remain blank/head-free,
nor does it establish a global finite-window/infinite-tape trajectory
correspondence. Those require a no-head-escape and tape-symbol preservation
argument, followed by induction over layers.

No circuit-size, uniformity, or P-vs-NP conclusion follows.
