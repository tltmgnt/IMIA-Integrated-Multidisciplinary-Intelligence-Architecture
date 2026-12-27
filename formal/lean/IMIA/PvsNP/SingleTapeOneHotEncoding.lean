import Mathlib
import IMIA.PvsNP.SingleTapeLocalTransition

/-!
# D11-R03: finite one-hot encoding of a tape cell

A symbol is represented by exactly one active Γ-wire. The optional head
marker is represented by Q-wires with at most one active state wire; all
head wires are false when the cell has no head. This is an encoding layer,
not yet a Boolean implementation of the transition function.
-/

namespace IMIA.PvsNP

/-- Boolean wires for one tape cell over finite state and alphabet types. -/
structure EncodedTMCell (Q Γ : Type) where
  symbolBits : Γ → Bool
  headBits : Q → Bool

/-- Exactly one wire in a family is active. -/
def IsOneHot {α : Type} (bits : α → Bool) : Prop :=
  ∃ active, bits active = true ∧ ∀ other, other ≠ active → bits other = false

/-- At most one wire in a family is active. -/
def IsAtMostOneHot {α : Type} (bits : α → Bool) : Prop :=
  ∀ first second, bits first = true → bits second = true → first = second

/-- A valid encoded cell has one symbol and at most one head-state marker. -/
def EncodedTMCell.Valid {Q Γ : Type} (cell : EncodedTMCell Q Γ) : Prop :=
  IsOneHot cell.symbolBits ∧ IsAtMostOneHot cell.headBits

/-- Encode a semantic cell as symbol and optional state one-hot wires. -/
def encodeTMCell {Q Γ : Type} [Fintype Q] [Fintype Γ]
    [DecidableEq Q] [DecidableEq Γ] (cell : TMCell Q Γ) :
    EncodedTMCell Q Γ :=
  { symbolBits := fun symbol => decide (cell.symbol = symbol)
    headBits := fun state => decide (cell.head = some state) }

/-- The active symbol wire is exactly the cell's semantic symbol. -/
theorem encodeTMCell_symbol_active {Q Γ : Type}
    [Fintype Q] [Fintype Γ] [DecidableEq Q] [DecidableEq Γ]
    (cell : TMCell Q Γ) :
    (encodeTMCell cell).symbolBits cell.symbol = true := by
  simp [encodeTMCell]

/-- Every nonmatching symbol wire is inactive. -/
theorem encodeTMCell_symbol_inactive {Q Γ : Type}
    [Fintype Q] [Fintype Γ] [DecidableEq Q] [DecidableEq Γ]
    (cell : TMCell Q Γ) (symbol : Γ) (hne : symbol ≠ cell.symbol) :
    (encodeTMCell cell).symbolBits symbol = false := by
  simp [encodeTMCell, ne_comm.mp hne]

/-- The semantic symbol encoding is exactly one-hot. -/
theorem encodeTMCell_symbol_one_hot {Q Γ : Type}
    [Fintype Q] [Fintype Γ] [DecidableEq Q] [DecidableEq Γ]
    (cell : TMCell Q Γ) :
    IsOneHot (encodeTMCell cell).symbolBits := by
  refine ⟨cell.symbol, encodeTMCell_symbol_active cell, ?_⟩
  intro other hne
  exact encodeTMCell_symbol_inactive cell other hne

/-- Two active head-state wires must denote the same state. -/
theorem encodeTMCell_head_at_most_one {Q Γ : Type}
    [Fintype Q] [Fintype Γ] [DecidableEq Q] [DecidableEq Γ]
    (cell : TMCell Q Γ) :
    IsAtMostOneHot (encodeTMCell cell).headBits := by
  intro first second hfirst hsecond
  simp [encodeTMCell] at hfirst hsecond
  exact Option.some.inj (hfirst.symm.trans hsecond)

/-- Encoding any semantic tape cell satisfies the local wire invariants. -/
theorem encodeTMCell_valid {Q Γ : Type}
    [Fintype Q] [Fintype Γ] [DecidableEq Q] [DecidableEq Γ]
    (cell : TMCell Q Γ) :
    (encodeTMCell cell).Valid := by
  exact ⟨encodeTMCell_symbol_one_hot cell, encodeTMCell_head_at_most_one cell⟩

/-- A cell without a semantic head has no active state wires. -/
theorem encodeTMCell_no_head_all_false {Q Γ : Type}
    [Fintype Q] [Fintype Γ] [DecidableEq Q] [DecidableEq Γ]
    (cell : TMCell Q Γ) (hnone : cell.head = none) (state : Q) :
    (encodeTMCell cell).headBits state = false := by
  simp [encodeTMCell, hnone]

/-- A cell with state q activates precisely the q head-state wire. -/
theorem encodeTMCell_head_active {Q Γ : Type}
    [Fintype Q] [Fintype Γ] [DecidableEq Q] [DecidableEq Γ]
    (cell : TMCell Q Γ) (state : Q) (hhead : cell.head = some state) :
    (encodeTMCell cell).headBits state = true := by
  simp [encodeTMCell, hhead]

end IMIA.PvsNP
