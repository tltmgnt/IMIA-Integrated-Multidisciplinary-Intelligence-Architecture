# D11-R03: Concrete Finite-Window Wire Map

## Coordinate convention

For an output cell at finite position `p : Fin width`, the local neighborhood
slots are fixed as:

- slot 0: left source, mapped to `p - 1` when it exists;
- slot 1: center source, mapped to `p`;
- slot 2: right source, mapped to `p + 1` when it exists.

A missing left or right source maps to `none`, causing the generic adapter
to substitute a Boolean constant rather than a nonexistent global input.

## Boundary encoding

The boundary constant function is the one-hot encoding of the designated
blank cell:

- symbol wire `symbol`: `blank.symbol = symbol`;
- every head-state wire: `false`.

The file includes lemmas for the left boundary, center mapping, right
interior mapping, right boundary, blank symbol bits, and blank head bits.

## Composition

`finiteWindowConcreteSubstitution_eval` instantiates the generic
substitution identity with the concrete coordinate map and blank constants.
This establishes the substitution plumbing for a given local circuit and
global assignment.

## Remaining obligations

This change does not yet prove that the induced local assignment equals the
canonical encoding of the semantic neighborhood selected by
`finiteWindowLeft`, `cells position`, and `finiteWindowRight`. It also
does not assemble all per-cell output circuits into a single `CircuitLayer`,
prove output-wire semantic correspondence, or establish the aggregate
gate-count bound. Those remain explicit next proof obligations.
