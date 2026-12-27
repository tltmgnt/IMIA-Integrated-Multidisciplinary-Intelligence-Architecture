import Mathlib

/-!
# D11-R03: frozen single-tape local transition specification

This module makes the local dependency pattern explicit. A cell's next
symbol depends on its own current symbol/head marker; its next head marker
can arrive only from the left, center, or right cell. The transition table
is total, so halting behavior must be made absorbing by the machine
instantiation.

This is a semantic specification, not yet a Boolean encoding or circuit
compiler. The next bridge must encode finite Q and Γ values as one-hot bits,
compile this finite function, and prove representation correspondence.
-/

namespace IMIA.PvsNP

/-- Head movement in the frozen one-tape model. -/
inductive HeadMove where
  | left
  | stay
  | right
  deriving DecidableEq, Repr

/-- One machine transition: next state, symbol written, and head movement. -/
structure TMAction (Q Γ : Type) where
  nextState : Q
  writeSymbol : Γ
  move : HeadMove

/-- A total deterministic transition table. -/
abbrev TMTransition (Q Γ : Type) := Q → Γ → TMAction Q Γ

/-- A tape cell stores its symbol and either no head or the current state. -/
structure TMCell (Q Γ : Type) where
  symbol : Γ
  head : Option Q
  deriving DecidableEq, Fintype

/-- A two-way-infinite tape configuration. -/
abbrev TMConfig (Q Γ : Type) := ℤ → TMCell Q Γ

/-- Return the state marker sent from one source cell in a specified
    direction, if that source cell contains the head and its transition
    moves in that direction. -/
def incomingHead {Q Γ : Type}
    (δ : TMTransition Q Γ) (source : TMCell Q Γ)
    (direction : HeadMove) : Option Q :=
  match source.head with
  | none => none
  | some q =>
      let action := δ q source.symbol
      if action.move = direction then some action.nextState else none

/-- Prefer the first present candidate. On well-formed configurations with
    exactly one head, at most one of the three candidates is present. -/
def firstHead {Q : Type} (first second : Option Q) : Option Q :=
  match first with
  | some q => some q
  | none => second

/-- The local next-cell rule. The center symbol is rewritten only when the
    head is currently at the center. A next head marker can arrive from
    left (moving right), center (staying), or right (moving left). -/
def localStepCell {Q Γ : Type}
    (δ : TMTransition Q Γ)
    (left center right : TMCell Q Γ) : TMCell Q Γ :=
  { symbol := match center.head with
      | none => center.symbol
      | some q => (δ q center.symbol).writeSymbol
    , head := firstHead
        (incomingHead δ left .right)
        (firstHead (incomingHead δ center .stay)
          (incomingHead δ right .left))
  }

/-- Apply the local rule at every integer tape position. -/
def stepConfig {Q Γ : Type}
    (δ : TMTransition Q Γ) (config : TMConfig Q Γ) :
    TMConfig Q Γ :=
  fun position =>
    localStepCell δ (config (position - 1)) (config position)
      (config (position + 1))

/-- The global update at a position is exactly the local three-cell rule.
    This theorem fixes the dependency window used by the later circuit
    encoding. -/
theorem stepConfig_is_local {Q Γ : Type}
    (δ : TMTransition Q Γ) (config : TMConfig Q Γ)
    (position : ℤ) :
    stepConfig δ config position =
      localStepCell δ (config (position - 1)) (config position)
        (config (position + 1)) := rfl

/-- A cell without the head retains its tape symbol. -/
theorem localStepCell_preserves_unscanned_symbol
    {Q Γ : Type} (δ : TMTransition Q Γ)
    (left center right : TMCell Q Γ)
    (hcenter : center.head = none) :
    (localStepCell δ left center right).symbol = center.symbol := by
  simp [localStepCell, hcenter]

/-- A cell containing the head receives the symbol written by the
    transition table. -/
theorem localStepCell_writes_scanned_symbol
    {Q Γ : Type} (δ : TMTransition Q Γ)
    (left center right : TMCell Q Γ) (q : Q)
    (hcenter : center.head = some q) :
    (localStepCell δ left center right).symbol =
      (δ q center.symbol).writeSymbol := by
  simp [localStepCell, hcenter]

/-- A head arriving from the left is represented when the left source
    contains the head and its transition moves right, provided the other
    two source cells contain no head. -/
theorem localStepCell_head_arrives_from_left
    {Q Γ : Type} (δ : TMTransition Q Γ)
    (left center right : TMCell Q Γ) (q : Q)
    (hleft : left.head = some q)
    (hcenter : center.head = none)
    (hright : right.head = none)
    (hmove : (δ q left.symbol).move = .right) :
    (localStepCell δ left center right).head =
      some (δ q left.symbol).nextState := by
  simp [localStepCell, incomingHead, firstHead, hleft, hcenter, hright, hmove]

/-- A head staying at the center is represented by the center transition. -/
theorem localStepCell_head_stays_at_center
    {Q Γ : Type} (δ : TMTransition Q Γ)
    (left center right : TMCell Q Γ) (q : Q)
    (hleft : left.head = none)
    (hcenter : center.head = some q)
    (hright : right.head = none)
    (hmove : (δ q center.symbol).move = .stay) :
    (localStepCell δ left center right).head =
      some (δ q center.symbol).nextState := by
  simp [localStepCell, incomingHead, firstHead, hleft, hcenter, hright, hmove]

/-- A head arriving from the right is represented when the right source
    contains the head and its transition moves left, provided the other
    two source cells contain no head. -/
theorem localStepCell_head_arrives_from_right
    {Q Γ : Type} (δ : TMTransition Q Γ)
    (left center right : TMCell Q Γ) (q : Q)
    (hleft : left.head = none)
    (hcenter : center.head = none)
    (hright : right.head = some q)
    (hmove : (δ q right.symbol).move = .left) :
    (localStepCell δ left center right).head =
      some (δ q right.symbol).nextState := by
  simp [localStepCell, incomingHead, firstHead, hleft, hcenter, hright, hmove]

end IMIA.PvsNP
