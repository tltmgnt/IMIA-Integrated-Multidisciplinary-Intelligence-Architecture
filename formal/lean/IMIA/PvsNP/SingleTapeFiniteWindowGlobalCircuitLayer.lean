import Mathlib
import IMIA.PvsNP.SingleTapeLayeredCircuit
import IMIA.PvsNP.SingleTapeFiniteWindowAssignmentCorrespondence

/-!
# D11-R03: assemble the finite-window transition as one global circuit layer

For each finite-window position and each output symbol/head wire, substitute
the position's concrete three-cell local circuit into the shared global
finite-window input interface. The resulting family is a single synchronous
CircuitLayer: every output reads the same prior-window assignment.

The pointwise theorem below connects the assembled layer to the canonical
encoding of finiteWindowStep. The designated boundary cell must be headless.
This file does not yet prove the aggregate gate-count bound, multi-layer
circuit unrolling, a uniform generator, or a polynomial-size simulation.
-/

namespace IMIA.PvsNP

/-- Compile one global output coordinate by wiring its local three-cell
circuit into the shared finite-window input interface. -/
noncomputable def compileFiniteWindowGlobalOutput
    {Q Γ : Type} [Fintype Q] [Fintype Γ]
    [DecidableEq Q] [DecidableEq Γ]
    (width : ℕ) (δ : TMTransition Q Γ) (blank : TMCell Q Γ)
    (output : FiniteWindowWire width Q Γ) :
    BoolCircuit (Fintype.card (FiniteWindowWire width Q Γ)) :=
  BoolCircuit.substitute (compileLocalCellOutput δ output.2)
    (finiteWindowWireReplacements
      (finiteWindowSymbolWireMap width output.1)
      (finiteWindowBlankBoundaryValue blank))

/-- Assemble all position/output-wire circuits into one synchronous global
finite-window circuit layer. -/
noncomputable def compileFiniteWindowGlobalCircuitLayer
    {Q Γ : Type} [Fintype Q] [Fintype Γ]
    [DecidableEq Q] [DecidableEq Γ]
    (width : ℕ) (δ : TMTransition Q Γ) (blank : TMCell Q Γ) :
    CircuitLayer (Fintype.card (FiniteWindowWire width Q Γ)) where
  outputs := fun index =>
    compileFiniteWindowGlobalOutput width δ blank
      ((finiteWindowWireEquivFin width Q Γ).symm index)

/-- Every assembled global output circuit computes the matching canonical
wire of the semantic finite-window successor, provided boundary padding is
the designated headless blank. -/
theorem compileFiniteWindowGlobalCircuitLayer_eval
    {Q Γ : Type} [Fintype Q] [Fintype Γ]
    [DecidableEq Q] [DecidableEq Γ]
    (width : ℕ) (δ : TMTransition Q Γ) (blank : TMCell Q Γ)
    (hblank : blank.head = none)
    (cells : Fin width → TMCell Q Γ)
    (index : Fin (Fintype.card (FiniteWindowWire width Q Γ))) :
    (compileFiniteWindowGlobalCircuitLayer width δ blank).eval
      (encodeFiniteWindowAssignment width cells) index =
    encodeFiniteWindowAssignment width (finiteWindowStep width δ blank cells)
      index := by
  rcases hdecomp : (finiteWindowWireEquivFin width Q Γ).symm index with
    ⟨position, wire⟩
  have hindex :
      finiteWindowWireEquivFin width Q Γ (position, wire) = index := by
    rw [← hdecomp]
    exact Equiv.apply_symm_apply (finiteWindowWireEquivFin width Q Γ) index
  rw [← hindex]
  cases wire with
  | inl symbol =>
      simp [CircuitLayer.eval, compileFiniteWindowGlobalCircuitLayer,
        compileFiniteWindowGlobalOutput,
        finiteWindowSubstitution_localNeighborhood, hblank,
        compileFiniteWindowCellOutput_eq_encodedCellBit,
        encodeFiniteWindowAssignment, encodeTMCell, finiteWindowWireEquivFin]
  | inr state =>
      simp [CircuitLayer.eval, compileFiniteWindowGlobalCircuitLayer,
        compileFiniteWindowGlobalOutput,
        finiteWindowSubstitution_localNeighborhood, hblank,
        compileFiniteWindowCellOutput_eq_encodedCellBit,
        encodeFiniteWindowAssignment, encodeTMCell, finiteWindowWireEquivFin]

end IMIA.PvsNP
