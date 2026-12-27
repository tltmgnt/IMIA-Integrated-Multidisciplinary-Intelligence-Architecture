# D11-R03: aggregate gate-count bound for the global layer

## Bound

Let
- (w) be the finite-window width,
- (Q) be the finite machine-state type,
- (Gamma) be the finite tape-alphabet type,
- (r = 3(|Gamma| + |Q|)) be the number of raw local three-cell input wires.

The direct local truth-table compiler supplies the per-output formula bound

[
B(Q,Gamma) = (2r+1)2^r.
]

The global finite-window interface has (w(|Gamma|+|Q|)) output wires.
Every local-to-global replacement is either a global input wire or a
Boolean boundary constant. Both have zero logical gate count, and the
substitution theorem proves that the formula-tree gate count is preserved
exactly.

Consequently the assembled one-step layer satisfies

[
operatorname{GateCount}(L_w)
leq
|mathrm{FiniteWindowWire}(w,Q,Gamma)|,B(Q,Gamma)
=
w(|Gamma|+|Q|),B(Q,Gamma).
]

The Lean development keeps the exact finite-cardinality expression in the
formal theorem, avoiding an unnecessary dependence on a chosen equivalence
for simplifying the wire count.

## Interpretation

For a fixed machine (fixed finite (Q) and (Gamma)), (B(Q,Gamma)) is
a machine-dependent constant. The one-step layer size is therefore linear
in the finite-window width.

The bound is exponential in the local input width (r); this is acceptable
as a constant only when the machine interface is fixed. It is not a
machine-independent polynomial bound when (Q) or (Gamma) are treated as
varying inputs.

## Formal artifacts

- `SingleTapeFiniteWindowGlobalCircuitLayerSize.lean`
- The theorem `compileFiniteWindowGlobalCircuitLayer_gateCount_le`
- The substitution-size lemma
  `BoolCircuit.substitute_gateCount_eq_of_replacements_zero`

## Not established

This is a one-layer formula-size bound. It does not yet prove the size of a
time-unrolled circuit, a uniform circuit-generation algorithm, a polynomial
bound in the original input length and running time, or an unrestricted
complexity-class simulation. No P-vs-NP conclusion is claimed.
