# D11-R05: explicit-index uniform finite-window circuit generator

## What is established

This module separates the finite-window wiring algorithm from arbitrary
finite-type enumeration. The caller supplies:

- an explicit equivalence from local per-cell wires to `Fin m`;
- an explicit equivalence from global finite-window wires to `Fin n`;
- a finite family of already-compiled local output circuits;
- the designated boundary cell.

The generator then constructs each global output by replacing local input
wires with explicit global input wires or boundary constants. It repeats
that layer exactly once per time step.

The formal results establish:

1. substitution/evaluation agreement for every Boolean input assignment;
2. exact preservation of local formula gate counts under wire substitution;
3. a global layer bound of `n * B` when each supplied local output has at
   most `B` gates;
4. exactly `T` generated layers and a total layered gate bound of
   `T * n * B`.

The definitions of the explicit-index generator do not invoke
`Fintype.equivFin` or classical finite-set enumeration. The caller's
explicit equivalences are data, not hidden choices.

## Uniformity boundary

This is uniform in window width and time horizon relative to the explicit
wire encodings and the supplied local output circuit family. The local
transition circuits are treated as fixed machine-dependent data. Generating
those local circuits from an encoded transition table, and charging that
preprocessing cost, are not proved here.

The size theorem counts logical gates in the layered network. It is not a
bit-cost theorem for writing a serialized circuit description. A subsequent
milestone must specify an encoding of circuits and prove a concrete
construction-time / output-length bound, including the encoding costs for
the transition table and wire indices.

## Complexity scope

For a fixed finite machine, `m` and the local output family are constants,
and `n` is proportional to the finite-window width. The theorem gives a
linear-in-`T*n` gate bound with a machine-dependent factor `B`. It does
not establish unrestricted P-versus-NP conclusions.
