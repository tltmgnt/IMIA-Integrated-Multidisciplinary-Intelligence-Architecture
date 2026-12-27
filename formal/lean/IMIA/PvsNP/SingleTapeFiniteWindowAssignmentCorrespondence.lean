import Mathlib
import IMIA.PvsNP.SingleTapeConcreteWindowWireMap
import IMIA.PvsNP.SingleTapeFiniteWindowCircuitCorrespondence

/-!
# D11-R03: concrete local assignment correspondence

This module proves that the concrete finite-window wire map, together
with the explicit blank boundary constants, induces exactly the canonical
left/center/right one-hot assignment consumed by the local transition
circuit. The headless-blank hypothesis is explicit: a boundary cell is
represented by the designated blank symbol and no active head-state bit.

This closes the semantic interface between global finite-window wires and
the existing per-cell circuit compiler. It does not yet assemble all output
circuits into a shared global CircuitLayer or establish its aggregate
size bound.
-/

namespace IMIA.PvsNP

/-- Canonical Boolean assignment to every symbol/head wire in a finite
window. -/
noncomputable def encodeFiniteWindowAssignment
    {Q Γ : Type} [Fintype Q] [Fintype Γ]
    [DecidableEq Q] [DecidableEq Γ]
    (width : ℕ) (cells : Fin width → TMCell Q Γ) :
    BoolAssignment (Fintype.card (FiniteWindowWire width Q Γ)) :=
  fun index =>
    match (finiteWindowWireEquivFin width Q Γ).symm index with
    | (position, Sum.inl symbol) =>
        decide ((cells position).symbol = symbol)
    | (position, Sum.inr state) =>
        decide ((cells position).head = some state)

/-- The concrete wire adapter induces exactly the canonical local
left/center/right one-hot assignment when the global wires encode cells
and the designated boundary cell is blank and headless. -/
theorem finiteWindowLocalAssignment_eq_encodeNeighborhood
    {Q Γ : Type} [Fintype Q] [Fintype Γ]
    [DecidableEq Q] [DecidableEq Γ]
    (width : ℕ) (blank : TMCell Q Γ) (hblank : blank.head = none)
    (cells : Fin width → TMCell Q Γ) (position : Fin width) :
    finiteWindowLocalAssignment
        (finiteWindowSymbolWireMap width position)
        (finiteWindowBlankBoundaryValue blank)
        (encodeFiniteWindowAssignment width cells) =
      encodePerCellNeighborhood
        (finiteWindowLeft width blank cells position,
          cells position,
          finiteWindowRight width blank cells position) := by
  funext localIndex
  let wire := perCellWireEquivFin.symm localIndex
  have hindex : perCellWireEquivFin wire = localIndex :=
    Equiv.apply_symm_apply perCellWireEquivFin localIndex
  rw [← hindex]
  cases wire with
  | inl pair =>
      rcases pair with ⟨slot, symbol⟩
      fin_cases slot <;>
        simp [finiteWindowLocalAssignment, finiteWindowSymbolWireMap,
          finiteWindowSourceIndex, finiteWindowBlankBoundaryValue,
          encodeFiniteWindowAssignment, encodePerCellNeighborhood,
          neighborhoodCell, finiteWindowLeft, finiteWindowRight, hblank] <;>
        split_ifs <;> simp_all [finiteWindowLocalAssignment,
          finiteWindowSymbolWireMap, finiteWindowSourceIndex,
          finiteWindowBlankBoundaryValue, encodeFiniteWindowAssignment,
          encodePerCellNeighborhood, neighborhoodCell,
          finiteWindowLeft, finiteWindowRight, hblank] <;>
        split_ifs <;> simp_all [finiteWindowLocalAssignment,
          finiteWindowSymbolWireMap, finiteWindowSourceIndex,
          finiteWindowBlankBoundaryValue, encodeFiniteWindowAssignment,
          encodePerCellNeighborhood, neighborhoodCell,
          finiteWindowLeft, finiteWindowRight, hblank]
  | inr pair =>
      rcases pair with ⟨slot, state⟩
      fin_cases slot <;>
        simp [finiteWindowLocalAssignment, finiteWindowSymbolWireMap,
          finiteWindowSourceIndex, finiteWindowBlankBoundaryValue,
          encodeFiniteWindowAssignment, encodePerCellNeighborhood,
          neighborhoodCell, finiteWindowLeft, finiteWindowRight, hblank] <;>
        split_ifs <;>
        simp_all [finiteWindowLocalAssignment, finiteWindowSymbolWireMap,
          finiteWindowSourceIndex, finiteWindowBlankBoundaryValue,
          encodeFiniteWindowAssignment, encodePerCellNeighborhood,
          neighborhoodCell, finiteWindowLeft, finiteWindowRight, hblank]

/-- After substitution, the local circuit sees the same assignment as the
semantic finite-window neighborhood encoder. -/
theorem finiteWindowSubstitution_localNeighborhood
    {Q Γ : Type} [Fintype Q] [Fintype Γ]
    [DecidableEq Q] [DecidableEq Γ]
    (width : ℕ) (δ : TMTransition Q Γ) (blank : TMCell Q Γ)
    (hblank : blank.head = none)
    (cells : Fin width → TMCell Q Γ) (position : Fin width)
    (wire : CellOutputWire Q Γ) :
    (BoolCircuit.substitute (compileLocalCellOutput δ wire)
      (finiteWindowWireReplacements
        (finiteWindowSymbolWireMap width position)
        (finiteWindowBlankBoundaryValue blank))).eval
        (encodeFiniteWindowAssignment width cells) =
      (compileLocalCellOutput δ wire).eval
        (encodePerCellNeighborhood
          (finiteWindowLeft width blank cells position,
            cells position,
            finiteWindowRight width blank cells position)) := by
  rw [finiteWindowConcreteSubstitution_eval]
  rw [finiteWindowLocalAssignment_eq_encodeNeighborhood
    width blank hblank cells position]

end IMIA.PvsNP
