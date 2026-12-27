import Mathlib
import IMIA.PvsNP.SingleTapeFiniteWindowWireAdapter
import IMIA.PvsNP.SingleTapeFiniteWindow
import IMIA.PvsNP.SingleTapeOneHotEncoding

/-!
# D11-R03: concrete finite-window neighborhood wire map

For a fixed output position, local slots 0, 1, and 2 denote the left,
center, and right source cells. Existing cells map to their global
finite-window wires. A missing exterior neighbor maps to no global wire
and is supplied by the explicit one-hot blank boundary assignment.

This module fixes the coordinate convention and proves the boundary
constant bits. The full assembled layer and its semantic theorem remain
separate obligations.
-/

namespace IMIA.PvsNP

/-- The finite-window source cell corresponding to a local neighborhood
slot: 0 = left, 1 = center, 2 = right. -/
def finiteWindowSourceIndex (width : ℕ) (position : Fin width)
    (slot : Fin 3) : Option (Fin width) :=
  if hleft : slot.val = 0 then
    if hboundary : position.val = 0 then none
    else some ⟨position.val - 1, by omega⟩
  else if hcenter : slot.val = 1 then
    some position
  else if hright : slot.val = 2 then
    if hboundary : position.val + 1 < width then
      some ⟨position.val + 1, hboundary⟩
    else none
  else none

/-- Concrete local-to-global map for symbol wires. -/
def finiteWindowSymbolWireMap (width : ℕ) (position : Fin width) :
    PerCellWire Q Γ → Option (FiniteWindowWire width Q Γ) :=
  fun wire =>
    match wire with
    | Sum.inl (slot, symbol) =>
        (finiteWindowSourceIndex width position slot).map
          (fun source => (source, Sum.inl symbol))
    | Sum.inr (slot, state) =>
        (finiteWindowSourceIndex width position slot).map
          (fun source => (source, Sum.inr state))

/-- Boundary wires encode the designated blank cell: its symbol is one-hot
and every head-state bit is false. -/
def finiteWindowBlankBoundaryValue [DecidableEq Γ] (blank : TMCell Q Γ) :
    PerCellWire Q Γ → Bool
  | Sum.inl (_, symbol) => decide (blank.symbol = symbol)
  | Sum.inr _ => false

/-- At the leftmost output position, the left local slot has no global
source and is therefore supplied by the blank boundary constants. -/
theorem finiteWindowSourceIndex_left_boundary
    (width : ℕ) (position : Fin width) (h : position.val = 0) :
    finiteWindowSourceIndex width position ⟨0, by omega⟩ = none := by
  simp [finiteWindowSourceIndex, h]

/-- The center local slot always maps to the output position itself. -/
theorem finiteWindowSourceIndex_center
    (width : ℕ) (position : Fin width) :
    finiteWindowSourceIndex width position ⟨1, by omega⟩ = some position := by
  simp [finiteWindowSourceIndex]

/-- The right local slot maps to the next finite position whenever it
exists. -/
theorem finiteWindowSourceIndex_right_interior
    (width : ℕ) (position : Fin width) (h : position.val + 1 < width) :
    finiteWindowSourceIndex width position ⟨2, by omega⟩ =
      some ⟨position.val + 1, h⟩ := by
  simp [finiteWindowSourceIndex, h]

/-- At the rightmost output position, the right local slot has no global
source and is supplied by the blank boundary constants. -/
theorem finiteWindowSourceIndex_right_boundary
    (width : ℕ) (position : Fin width) (h : ¬ position.val + 1 < width) :
    finiteWindowSourceIndex width position ⟨2, by omega⟩ = none := by
  simp [finiteWindowSourceIndex, h]

/-- The boundary symbol constants are exactly the one-hot blank-symbol
encoding. -/
theorem finiteWindowBlankBoundaryValue_symbol
    [Fintype Q] [Fintype Γ] [DecidableEq Q] [DecidableEq Γ]
    (blank : TMCell Q Γ) (symbol : Γ) :
    finiteWindowBlankBoundaryValue blank (Sum.inl ((0 : Fin 3), symbol)) =
      (encodeTMCell blank).symbolBits symbol := by
  rfl

/-- The boundary head-state constants are all false, as required for a
blank cell with no head. -/
theorem finiteWindowBlankBoundaryValue_head
    [Fintype Q] [Fintype Γ] [DecidableEq Q] [DecidableEq Γ]
    (blank : TMCell Q Γ) (hblank : blank.head = none) (state : Q) :
    finiteWindowBlankBoundaryValue blank (Sum.inr ((0 : Fin 3), state)) =
      (encodeTMCell blank).headBits state := by
  simp [finiteWindowBlankBoundaryValue, encodeTMCell, hblank]

/-- The concrete map and boundary constants are ready to be passed to the
generic substitution theorem for each output position. -/
theorem finiteWindowConcreteSubstitution_eval
    [Fintype Q] [Fintype Γ] [DecidableEq Γ]
    (width : ℕ) (position : Fin width)
    (localCircuit : BoolCircuit (Fintype.card (PerCellWire Q Γ)))
    (blank : TMCell Q Γ)
    (globalAssignment :
      BoolAssignment (Fintype.card (FiniteWindowWire width Q Γ))) :
    (BoolCircuit.substitute localCircuit
      (finiteWindowWireReplacements
        (finiteWindowSymbolWireMap width position)
        (finiteWindowBlankBoundaryValue blank))).eval
        globalAssignment =
      localCircuit.eval
        (finiteWindowLocalAssignment
          (finiteWindowSymbolWireMap width position)
          (finiteWindowBlankBoundaryValue blank)
          globalAssignment) := by
  exact finiteWindowSubstitution_eval localCircuit
    (finiteWindowSymbolWireMap width position)
    (finiteWindowBlankBoundaryValue blank) globalAssignment

end IMIA.PvsNP
