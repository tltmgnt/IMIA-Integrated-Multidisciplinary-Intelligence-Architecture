# D11-R03: Finite-Window Wire Adapter

## Purpose

This change adds an exact adapter between a local three-cell Boolean
circuit and a global finite-window wire interface.

A global wire is a pair:

- a finite tape position; and
- either a symbol coordinate or a head-state coordinate.

For each local wire, the adapter accepts a partial local-to-global map:

- `some globalWire`: substitute the corresponding global input wire;
- `none`: substitute an explicit Boolean boundary constant.

The boundary constant is supplied per local wire, allowing the machine-specific
instantiation to encode the designated blank cell as one active blank-symbol
bit and inactive head-state bits.

## Formal result

`finiteWindowSubstitution_eval` proves that evaluating the substituted
circuit over the global assignment is exactly the same as evaluating the
original local circuit over the induced local assignment. The identity covers
both global-wire references and boundary constants.

The new module is registered in `formal/lean/IMIA.lean`.

## Deliberate scope boundary

This is a generic adapter, not yet the concrete finite-window layer. The
following obligations remain:

1. Define and verify the concrete left/center/right coordinate map for every
   finite-window position.
2. Instantiate boundary values from the one-hot encoding of the designated
   blank cell.
3. Assemble every symbol/head output bit into one shared `CircuitLayer`.
4. Prove the assembled layer computes `finiteWindowStep` on canonical
   one-hot configurations.
5. Prove an aggregate gate-count bound and then multi-layer circuit/semantic
   execution correspondence.

No uniform circuit generator, polynomial-size theorem in input length, or
P-vs-NP conclusion is claimed.
