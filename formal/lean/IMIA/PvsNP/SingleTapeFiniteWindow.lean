import Mathlib
import IMIA.PvsNP.SingleTapeLocalTransition

/-!
# D11-R03: finite tape-window semantics

A finite window is indexed by Fin width. The local transition at either
boundary receives a designated blank cell for the missing exterior
neighbor. Interior positions use their actual left, center, and right cells.

This gives a precise finite-state layer semantics for a later circuit
unrolling. It does not by itself prove that a chosen window is large enough
for a T-step computation: that requires a no-head-escape invariant and a
separate relation between the finite window and the infinite-tape machine.
-/

namespace IMIA.PvsNP

/-- Read the left neighbor, supplying blank at the left boundary. -/
def finiteWindowLeft {Q Γ : Type} (width : ℕ)
    (blank : TMCell Q Γ) (cells : Fin width → TMCell Q Γ)
    (position : Fin width) : TMCell Q Γ :=
  if h : position.val = 0 then blank
  else cells ⟨position.val - 1, by omega⟩

/-- Read the right neighbor, supplying blank at the right boundary. -/
def finiteWindowRight {Q Γ : Type} (width : ℕ)
    (blank : TMCell Q Γ) (cells : Fin width → TMCell Q Γ)
    (position : Fin width) : TMCell Q Γ :=
  if h : position.val + 1 < width then
    cells ⟨position.val + 1, h⟩
  else blank

/-- One synchronous finite-window transition layer. Every output cell is
    computed from the prior layer's three-cell neighborhood. -/
def finiteWindowStep {Q Γ : Type} (width : ℕ)
    (δ : TMTransition Q Γ) (blank : TMCell Q Γ)
    (cells : Fin width → TMCell Q Γ) : Fin width → TMCell Q Γ :=
  fun position =>
    localStepCell δ
      (finiteWindowLeft width blank cells position)
      (cells position)
      (finiteWindowRight width blank cells position)

/-- The finite-window update is exactly its boundary-aware local rule. -/
theorem finiteWindowStep_is_local {Q Γ : Type} (width : ℕ)
    (δ : TMTransition Q Γ) (blank : TMCell Q Γ)
    (cells : Fin width → TMCell Q Γ) (position : Fin width) :
    finiteWindowStep width δ blank cells position =
      localStepCell δ
        (finiteWindowLeft width blank cells position)
        (cells position)
        (finiteWindowRight width blank cells position) := rfl

/-- At an interior position, the finite-window update uses the actual
    neighboring cells, with no boundary padding. -/
theorem finiteWindowStep_interior {Q Γ : Type} (width : ℕ)
    (δ : TMTransition Q Γ) (blank : TMCell Q Γ)
    (cells : Fin width → TMCell Q Γ) (position : Fin width)
    (hleft : position.val ≠ 0)
    (hright : position.val + 1 < width) :
    finiteWindowStep width δ blank cells position =
      localStepCell δ
        (cells ⟨position.val - 1, by omega⟩)
        (cells position)
        (cells ⟨position.val + 1, hright⟩) := by
  simp [finiteWindowStep, finiteWindowLeft, finiteWindowRight, hleft, hright]

/-- The left boundary is explicitly supplied with the designated blank
    cell. -/
theorem finiteWindowLeft_boundary {Q Γ : Type} (width : ℕ)
    (blank : TMCell Q Γ) (cells : Fin width → TMCell Q Γ)
    (position : Fin width) (h : position.val = 0) :
    finiteWindowLeft width blank cells position = blank := by
  simp [finiteWindowLeft, h]

/-- The right boundary is explicitly supplied with the designated blank
    cell whenever no right neighbor index exists. -/
theorem finiteWindowRight_boundary {Q Γ : Type} (width : ℕ)
    (blank : TMCell Q Γ) (cells : Fin width → TMCell Q Γ)
    (position : Fin width) (h : ¬ position.val + 1 < width) :
    finiteWindowRight width blank cells position = blank := by
  simp [finiteWindowRight, h]

/-- A blank cell with no head remains head-free when used as a source:
    this records the boundary-padding property needed by the later
    no-head-escape argument. -/
theorem finiteWindowBlank_has_no_head {Q Γ : Type}
    (blank : TMCell Q Γ) (hblank : blank.head = none) :
    blank.head = none := hblank

end IMIA.PvsNP
