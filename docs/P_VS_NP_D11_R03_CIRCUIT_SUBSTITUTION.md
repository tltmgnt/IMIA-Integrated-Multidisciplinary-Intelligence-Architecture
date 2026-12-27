# D11-R03: compositional Boolean circuit substitution

## Result

`BoolCircuit.substitute` replaces every input of a local formula circuit
with a circuit over a larger interface. The key theorem,
`BoolCircuit.eval_substitute`, proves that evaluation of the substituted
circuit is exactly evaluation of the original circuit on the outputs of
the replacement circuits. Identity substitution is also proved.

## Why this is needed

The local transition circuits currently consume a three-cell neighborhood
interface. A finite-window circuit layer must connect those local inputs to
global configuration wires, while injecting the designated blank constants
at the two boundaries. Circuit substitution provides the compositional
operation for that wiring without relying on informal gate sharing.

## Scope

This is a generic circuit-composition primitive. It does not yet provide
the finite-window wire-index map, assemble a machine-specific global layer,
or establish its gate-count bound. No multi-layer machine simulation or
P-vs-NP conclusion is claimed.
