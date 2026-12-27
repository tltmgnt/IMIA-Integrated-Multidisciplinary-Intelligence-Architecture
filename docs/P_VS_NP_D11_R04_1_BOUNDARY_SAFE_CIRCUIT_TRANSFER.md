# D11-R04.1 — Boundary-safe finite-window circuit transfer

## Objective

Close the semantic gap between the finite-window circuit network and the
intended single-tape machine execution over a declared finite horizon.

## Formal composition

The new Lean module
`IMIA.PvsNP.SingleTapeFiniteWindowCircuitInitialClearance` composes:

1. `iterateFiniteWindow_eq_semantic_restriction_of_initial_clearance`,
   which derives finite-window agreement and blank boundary invariants from
   the initial slice and explicit head-clearance inequalities; and
2. `runFiniteWindowCircuitLayers_eq_encode_iterate`, which proves that
   the repeated global circuit layer computes the iterated finite-window
   semantics on canonical one-hot assignments.

The composed theorem,
`runFiniteWindowCircuitLayers_eq_encode_semantic_slice_of_initial_clearance`,
states that the circuit network's output equals the canonical one-hot
encoding of the actual semantic configuration restricted to the selected
window.

## Assumptions and indexing

The theorem retains the existing coordinate convention and exact clearance
conditions:

- `3 ≤ width`;
- the designated blank cell is headless;
- the initial finite window equals the semantic configuration slice;
- both initial finite-window boundary cells equal the designated blank;
- left clearance:
  `origin + horizon + 2 ≤ frame.position`;
- right clearance:
  `frame.position + horizon + 1 < origin + width - 3`.

The left/right margins are not silently symmetrized. They reflect the
existing `finiteWindowSlice` and neighborhood conventions. The Lean
statement is the authoritative specification.

## Complexity statement

The existing layered gate bound is re-exported alongside the semantic
transfer theorem:

`GateCount ≤ horizon × (FiniteWindowWireCount × finiteWindowLocalGateBound)`.

This is a logical layered-network gate count, not a bit-cost bound for
serializing the circuit description or generating local circuits from an
encoded transition table.

## Verification boundary

The theorem is finite-horizon and conditional on the listed initialization
and clearance hypotheses. It does not establish a uniform machine-to-circuit
compiler, a serialized output-length bound, unrestricted polynomial-time
simulation, or any P-versus-NP conclusion.

## Next work

- Obtain exact-head Lean and aggregate-library CI evidence.
- Add independent executable tests for width/horizon and boundary edge cases.
- Specify and prove a circuit serialization format and bit-cost bound.
- Separately construct local transition circuits from encoded machine
  descriptions and account for preprocessing.
