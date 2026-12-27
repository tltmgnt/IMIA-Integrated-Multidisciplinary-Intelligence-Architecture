import IMIA.PvsNP.SingleTapeFiniteWindowRestriction

/-!
# D11-R03: local stability away from the semantic head

A cell whose three-cell update neighborhood contains no head is unchanged
by the frozen local transition rule. Consequently, a blank cell remains
blank whenever its entire update neighborhood is head-free. This is the
local preservation fact needed to lift a head-displacement margin into an
exterior-blankness invariant for finite-window simulations.

This module proves only a one-layer local statement. A full trajectory
invariant must still combine it with the semantic head-displacement bound
and the initial input-support condition.
-/

namespace IMIA.PvsNP

/-- If no head occurs in a cell's three-cell source neighborhood, the
local transition leaves the center cell exactly unchanged. -/
theorem localStepCell_eq_center_of_head_free
    {Q Γ : Type} (δ : TMTransition Q Γ)
    (left center right : TMCell Q Γ)
    (hleft : left.head = none)
    (hcenter : center.head = none)
    (hright : right.head = none) :
    localStepCell δ left center right = center := by
  cases center with
  | mk symbol head =>
      simp only at hcenter
      subst head
      cases left with
      | mk leftSymbol leftHead =>
          simp only at hleft
          subst leftHead
          cases right with
          | mk rightSymbol rightHead =>
              simp only at hright
              subst rightHead
              rfl

/-- At a position whose left, center, and right source cells are head-free,
the global semantic update leaves that position unchanged. -/
theorem stepConfig_eq_config_of_head_free_neighborhood
    {Q Γ : Type} (δ : TMTransition Q Γ)
    (config : TMConfig Q Γ) (position : ℤ)
    (hleft : (config (position - 1)).head = none)
    (hcenter : (config position).head = none)
    (hright : (config (position + 1)).head = none) :
    stepConfig δ config position = config position := by
  rw [stepConfig_is_local]
  exact localStepCell_eq_center_of_head_free δ
    (config (position - 1)) (config position) (config (position + 1))
    hleft hcenter hright

/-- A designated blank cell is preserved at a position whenever its full
three-cell update neighborhood is head-free and the center is blank. -/
theorem stepConfig_preserves_blank_at_head_free_neighborhood
    {Q Γ : Type} (δ : TMTransition Q Γ)
    (config : TMConfig Q Γ) (position : ℤ)
    (blank : TMCell Q Γ)
    (hcenter : config position = blank)
    (hleft : (config (position - 1)).head = none)
    (hcenterHead : (config position).head = none)
    (hright : (config (position + 1)).head = none) :
    stepConfig δ config position = blank := by
  rw [stepConfig_eq_config_of_head_free_neighborhood
    δ config position hleft hcenterHead hright]
  exact hcenter

end IMIA.PvsNP
