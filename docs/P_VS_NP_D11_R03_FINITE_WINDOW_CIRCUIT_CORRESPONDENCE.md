# D11-R03: finite-window Boolean circuit correspondence

## Result

The finite-window local circuit bridge connects the previously compiled
three-cell Boolean output family to the boundary-aware finite-window
transition. For every finite tape position and every symbol/head output
wire, evaluating the local circuit on the canonical one-hot encoding of
the exact neighborhood selected by `finiteWindowStep` returns the
corresponding bit of the semantic finite-window successor cell.

The proof covers both interior positions and boundary positions: the
existing `finiteWindowLeft` and `finiteWindowRight` functions supply the
designated padding cell where a neighbor is outside the window.

## Formal artifacts

- `SingleTapeFiniteWindowCircuitCorrespondence.lean`
- `compileFiniteWindowCellOutput`
- `compileFiniteWindowCellOutput_eq_encodedCellBit`

## Scope and limitations

This is a per-position, one-layer circuit/semantics correspondence. It
reuses the existing local truth-table circuit; it does not yet assemble
all output positions into one shared finite-window circuit layer, establish
a total gate-count bound for that assembled layer, or prove multi-layer
circuit execution agrees with the finite-window semantic iterator.

It is not a uniform circuit-generator theorem, a polynomial-size bound in
the machine input length, or a P-vs-NP result.
