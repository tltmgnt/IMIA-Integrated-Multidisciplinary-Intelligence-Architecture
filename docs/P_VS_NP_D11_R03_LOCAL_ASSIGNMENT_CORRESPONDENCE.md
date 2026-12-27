# D11-R03: Concrete finite-window local assignment correspondence

## Result

The Lean theorem `finiteWindowLocalAssignment_eq_encodeNeighborhood` proves that the concrete local-to-global wire map, applied to the canonical encoding of a finite-window configuration, induces exactly the canonical three-cell neighborhood assignment used by the existing local transition circuit.

The theorem explicitly assumes `blank.head = none`. This is necessary: the boundary constant function sets every head-state wire to false, so it can represent the semantic boundary cell only when that cell has no head. The blank symbol bits are represented one-hot by the designated blank symbol.

The companion theorem `finiteWindowSubstitution_localNeighborhood` combines this assignment equality with the generic circuit substitution identity. It establishes that a substituted local output circuit evaluates identically to the existing local circuit evaluated on the semantic finite-window neighborhood.

## Scope

This is an exact local-interface correspondence. It does not yet establish assembly of every output coordinate into one global `CircuitLayer`, correctness of the assembled layer on all encoded finite-window inputs, a summed gate-count bound for that layer, multi-layer circuit/semantic equivalence, a uniform circuit generator, or a polynomial-in-input-length bound. Those remain separate proof obligations. No unrestricted P-vs-NP conclusion follows from this result.
