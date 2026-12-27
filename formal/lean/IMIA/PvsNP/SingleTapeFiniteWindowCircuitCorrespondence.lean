import IMIA.PvsNP.SingleTapeFiniteWindow
import IMIA.PvsNP.SingleTapeLocalCircuitCorrespondence

/-!
# D11-R03: finite-window local circuit correspondence

This module connects the already compiled three-cell Boolean output family
to the boundary-aware finite-window transition. At each finite position,
the circuit receives the canonical per-cell one-hot encoding of the exact
left/center/right neighborhood selected by finiteWindowStep.

The result is a per-position, one-layer correspondence. It does not yet
assemble all positions into one shared finite-window circuit layer, prove
its size bound, or unroll multiple circuit layers.
-/

namespace IMIA.PvsNP

/-- The local Boolean output circuit computes the selected output bit of
the finite-window semantic update, including designated boundary padding. -/
theorem compileFiniteWindowCellOutput
    {Q Γ : Type} [Fintype Q] [Fintype Γ]
    [DecidableEq Q] [DecidableEq Γ]
    (width : ℕ) (δ : TMTransition Q Γ) (blank : TMCell Q Γ)
    (cells : Fin width → TMCell Q Γ) (position : Fin width)
    (wire : CellOutputWire Q Γ) :
    (compileLocalCellOutput δ wire).eval
      (encodePerCellNeighborhood
        (finiteWindowLeft width blank cells position,
          cells position,
          finiteWindowRight width blank cells position)) =
      cellOutputBit wire (finiteWindowStep width δ blank cells position) := by
  rw [finiteWindowStep_is_local]
  exact compileLocalCellOutput_encode δ wire
    (finiteWindowLeft width blank cells position,
      cells position,
      finiteWindowRight width blank cells position)

/-- Each finite-window output bit equals the corresponding canonical
symbol or head-state wire of the updated semantic cell. -/
theorem compileFiniteWindowCellOutput_eq_encodedCellBit
    {Q Γ : Type} [Fintype Q] [Fintype Γ]
    [DecidableEq Q] [DecidableEq Γ]
    (width : ℕ) (δ : TMTransition Q Γ) (blank : TMCell Q Γ)
    (cells : Fin width → TMCell Q Γ) (position : Fin width)
    (wire : CellOutputWire Q Γ) :
    (compileLocalCellOutput δ wire).eval
      (encodePerCellNeighborhood
        (finiteWindowLeft width blank cells position,
          cells position,
          finiteWindowRight width blank cells position)) =
      match wire with
      | Sum.inl symbol =>
          (encodeTMCell (finiteWindowStep width δ blank cells position)).symbolBits symbol
      | Sum.inr state =>
          (encodeTMCell (finiteWindowStep width δ blank cells position)).headBits state := by
  rw [compileFiniteWindowCellOutput]
  cases wire <;> simp [cellOutputBit, encodeTMCell]

end IMIA.PvsNP
