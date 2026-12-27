# D11-R03: Global finite-window circuit layer

## Objective

Assemble the verified local three-cell output circuits into one synchronous
Boolean circuit layer over the complete finite-window symbol/head wire
interface.

## Construction

For each output coordinate `(position, symbol-or-state)`:

1. Select the local three-cell output circuit for that output wire.
2. Apply the concrete left/center/right finite-window wire map.
3. Replace missing exterior neighbors with the designated blank-cell
   constants.
4. Treat every resulting circuit as an output of one shared
   `CircuitLayer`, whose inputs are the preceding finite-window assignment.

The implementation is in
`formal/lean/IMIA/PvsNP/SingleTapeFiniteWindowGlobalCircuitLayer.lean`.

## Formal result

`compileFiniteWindowGlobalCircuitLayer_eval` states pointwise that, for a
headless designated blank boundary cell, evaluating the assembled layer on
the canonical encoding of a finite-window configuration produces exactly
the canonical encoding of `finiteWindowStep` applied to that configuration.

This is a one-step finite-window circuit/semantics correspondence. It does
not establish that the finite window safely contains a particular
computation; that remains governed by the separate head-clearance and
boundary-stability results and their hypotheses.

## Explicit remaining obligations

- Compile and verify the pointwise theorem at the exact PR head.
- Prove an aggregate gate-count bound for the complete layer, accounting
  for every output coordinate and the local truth-table compiler bound.
- Lift the one-step result to a sequence of circuit layers.
- State and prove a uniform circuit-generation procedure and its resource
  bound in the machine/input parameters.
- Connect the finite-window construction to the intended complexity class
  statement without confusing a bounded-window result with an unrestricted
  theorem.

No P-vs-NP conclusion is claimed.
