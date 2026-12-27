# D11-R03: compositional layered circuit network

## Purpose

The direct local transition compiler currently emits a formula tree for each
output bit. Substituting one time layer's formula trees into the next layer
would duplicate earlier computations. That is the wrong representation for a
time-unrolled machine simulation: the same prior-layer cell wires feed several
neighboring local updates and must be shared as wires.

## Formalized in this increment

`formal/lean/IMIA/PvsNP/SingleTapeLayeredCircuit.lean` adds:

- `CircuitLayer m`: one formula circuit per output wire, all reading the
  same prior-layer assignment.
- `CircuitLayer.eval`: synchronous vector evaluation.
- `CircuitLayer.gateCount`: sum of the layer-local formula gates.
- `runCircuitLayers`: sequential evaluation without substituting earlier
  formula trees into later layers.
- `runCircuitLayers_append`: execution of concatenated layers factors
  through the intermediate wire vector.
- `circuitLayersGateCount_append`: exact additive gate accounting.

The representation is layered: each later layer references the previous
layer's outputs by input-wire index. Gate accounting sums the local gates
actually instantiated in each layer, rather than counting repeated
substitution expansions.

## Explicitly not yet established

This generic network is not yet a finite-window Turing-machine circuit.
Still required:

1. A finite tape-window wire layout with a proved boundary/blank-padding
   invariant for a time horizon T.
2. Reindexing each `compileLocalCellOutput` circuit onto the three
   neighboring cell bundles in the preceding global layer.
3. A layer-correctness induction connecting each output wire to
   `stepConfig` and hence to the T-step semantic configuration.
4. An acceptance/rejection output and absorbing halt-state convention.
5. A uniform generator from the finite transition table and computable T(n).
6. A polynomial gate bound in n from a polynomial time bound, with the
   machine-dependent local gate constant made explicit.

The local truth-table compiler remains exponential in its fixed local wire
width. For a fixed finite machine this width is constant, but that observation
alone does not prove the finite-window unrolling or uniformity.

No P vs NP conclusion is claimed.
