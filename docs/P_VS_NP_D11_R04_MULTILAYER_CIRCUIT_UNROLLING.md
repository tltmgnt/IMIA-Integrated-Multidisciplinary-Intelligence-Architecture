# D11-R04: Multi-layer finite-window circuit/semantic equivalence

## Result

This change time-unrolls the already verified global finite-window transition
layer by repeating it for a finite horizon. The Lean theorem
`runFiniteWindowCircuitLayers_eq_encode_iterate` states that the layered
Boolean circuit network, evaluated on the canonical one-hot encoding of an
initial finite-window tape, returns the canonical encoding of the tape after
the same number of semantic finite-window transitions.

The theorem explicitly requires a headless designated blank boundary. It
therefore composes with the existing conditional finite-window semantics;
it does not silently turn the finite-window model into an infinite-tape
simulation.

## Size accounting

The second theorem bounds the sum of formula gates across all layers by

`horizon * (number of finite-window output wires) * (local truth-table bound)`.

This is a compositional layered-network count. Outputs of earlier layers
are referenced as input wires by later layers; they are not recursively
substituted into later formula trees. For fixed finite machine alphabets,
the one-layer factor is linear in window width, so this establishes a
finite-horizon layered network with an explicit linear-in-horizon,
linear-in-window-width upper bound, with machine-dependent constants.

## Scope and remaining obligations

- The equivalence is for the finite-window transition semantics.
- Boundary blankness and head-clearance must still be established from
  initialization and execution horizon before transferring the result to
  the intended infinite-tape computation.
- This module does not yet prove a uniform machine-to-circuit generator or
  account for the bit-cost of generating the network.
- It does not prove a general polynomial-time simulation theorem or resolve
  P versus NP.
