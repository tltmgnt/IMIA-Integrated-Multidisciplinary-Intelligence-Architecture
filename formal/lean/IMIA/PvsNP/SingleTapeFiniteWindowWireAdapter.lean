import Mathlib
import IMIA.PvsNP.BooleanCircuitSubstitution
import IMIA.PvsNP.SingleTapeDirectCellCircuit

/-!
# D11-R03: finite-window wire adapter for local circuit substitution

This module gives the exact interface needed to connect a local
three-cell circuit to a finite-window global wire vector. Each local wire
is mapped either to a global finite-window wire or to an explicit Boolean
boundary value. The latter is where the one-hot encoding of the designated
blank cell is injected.

The coordinate map and boundary-value function are parameters here. This
keeps the adapter independent of a particular window origin and makes its
semantic contract explicit. A later machine-specific layer must instantiate
these parameters with the left/center/right coordinate map and the encoded
blank symbol/head bits, then prove the resulting output wires correspond to
finiteWindowStep.

The theorem below is an exact substitution/evaluation identity. It does not
by itself establish the required coordinate map, global layer assembly,
aggregate gate bound, or multi-layer circuit/semantic correspondence.
-/

namespace IMIA.PvsNP

/-- A global finite-window wire is a tape position paired with either a
    symbol coordinate or a head-state coordinate. -/
abbrev FiniteWindowWire (width : ℕ) (Q Γ : Type) :=
  Fin width × (Γ ⊕ Q)

/-- Finite indexing of the complete finite-window wire interface. -/
noncomputable def finiteWindowWireEquivFin
    (width : ℕ) (Q Γ : Type) [Fintype Q] [Fintype Γ] :
    FiniteWindowWire width Q Γ ≃
      Fin (Fintype.card (FiniteWindowWire width Q Γ)) :=
  Fintype.equivFin (FiniteWindowWire width Q Γ)

/-- Convert a partial local-to-global wire map into replacement circuits.
    A mapped local wire becomes a global input wire; an unmapped local wire
    becomes its supplied boundary constant. -/
noncomputable def finiteWindowWireReplacements
    {width : ℕ} {Q Γ : Type} [Fintype Q] [Fintype Γ]
    (wireMap : PerCellWire Q Γ → Option (FiniteWindowWire width Q Γ))
    (boundaryValue : PerCellWire Q Γ → Bool) :
    Fin (Fintype.card (PerCellWire Q Γ)) →
      BoolCircuit (Fintype.card (FiniteWindowWire width Q Γ)) :=
  fun localIndex =>
    match wireMap (perCellWireEquivFin.symm localIndex) with
    | some globalWire =>
        BoolCircuit.input (finiteWindowWireEquivFin width Q Γ globalWire)
    | none =>
        BoolCircuit.const (boundaryValue (perCellWireEquivFin.symm localIndex))

/-- The local assignment induced by a global finite-window assignment and
    the same partial wire map/boundary constants used for substitution. -/
noncomputable def finiteWindowLocalAssignment
    {width : ℕ} {Q Γ : Type} [Fintype Q] [Fintype Γ]
    (wireMap : PerCellWire Q Γ → Option (FiniteWindowWire width Q Γ))
    (boundaryValue : PerCellWire Q Γ → Bool)
    (globalAssignment :
      BoolAssignment (Fintype.card (FiniteWindowWire width Q Γ))) :
    BoolAssignment (Fintype.card (PerCellWire Q Γ)) :=
  fun localIndex =>
    match wireMap (perCellWireEquivFin.symm localIndex) with
    | some globalWire =>
        globalAssignment (finiteWindowWireEquivFin width Q Γ globalWire)
    | none =>
        boundaryValue (perCellWireEquivFin.symm localIndex)

/-- Substituting the finite-window adapter into any local circuit is exactly
    equivalent to evaluating that local circuit on the induced local
    assignment. This includes boundary wires replaced by constants. -/
theorem finiteWindowSubstitution_eval
    {width : ℕ} {Q Γ : Type} [Fintype Q] [Fintype Γ]
    (localCircuit : BoolCircuit (Fintype.card (PerCellWire Q Γ)))
    (wireMap : PerCellWire Q Γ → Option (FiniteWindowWire width Q Γ))
    (boundaryValue : PerCellWire Q Γ → Bool)
    (globalAssignment :
      BoolAssignment (Fintype.card (FiniteWindowWire width Q Γ))) :
    (BoolCircuit.substitute localCircuit
      (finiteWindowWireReplacements wireMap boundaryValue)).eval
        globalAssignment =
      localCircuit.eval
        (finiteWindowLocalAssignment wireMap boundaryValue globalAssignment) := by
  rw [BoolCircuit.eval_substitute]
  apply BoolCircuit.eval_congr
  intro localIndex
  cases hmap : wireMap (perCellWireEquivFin.symm localIndex) <;>
    simp [finiteWindowWireReplacements, finiteWindowLocalAssignment, hmap,
      BoolCircuit.eval]

end IMIA.PvsNP
