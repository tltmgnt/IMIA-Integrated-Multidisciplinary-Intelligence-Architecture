import IMIA.PvsNP.SingleTapeDirectionalHeadAccounting

/-!
# D11-R03: exact head-output characterization

The local update emits no head exactly when none of the three source cells
sends a head marker toward the output cell. Conversely, a head is emitted
exactly when at least one directional source contributes. This is the
complete local head-presence equation, without assuming a globally valid
one-head configuration.
-/

namespace IMIA.PvsNP

/-- The updated center is head-free iff all three directional incoming
markers are absent. -/
theorem localStepCell_head_none_iff_no_incoming
    {Q Γ : Type} (δ : TMTransition Q Γ)
    (left center right : TMCell Q Γ) :
    (localStepCell δ left center right).head = none ↔
      incomingHead δ left .right = none ∧
      incomingHead δ center .stay = none ∧
      incomingHead δ right .left = none := by
  cases hleft : incomingHead δ left .right <;>
    cases hcenter : incomingHead δ center .stay <;>
    cases hright : incomingHead δ right .left <;>
    simp [localStepCell, firstHead, hleft, hcenter, hright]

/-- The updated center contains a head iff at least one of the three
directional incoming markers is present. -/
theorem localStepCell_head_ne_none_iff_some_incoming
    {Q Γ : Type} (δ : TMTransition Q Γ)
    (left center right : TMCell Q Γ) :
    (localStepCell δ left center right).head ≠ none ↔
      incomingHead δ left .right ≠ none ∨
      incomingHead δ center .stay ≠ none ∨
      incomingHead δ right .left ≠ none := by
  cases hleft : incomingHead δ left .right <;>
    cases hcenter : incomingHead δ center .stay <;>
    cases hright : incomingHead δ right .left <;>
    simp [localStepCell, firstHead, hleft, hcenter, hright]

/-- Global form of the exact local output equation. -/
theorem stepConfig_head_none_iff_no_incoming
    {Q Γ : Type} (δ : TMTransition Q Γ)
    (config : TMConfig Q Γ) (position : ℤ) :
    (stepConfig δ config position).head = none ↔
      incomingHead δ (config (position - 1)) .right = none ∧
      incomingHead δ (config position) .stay = none ∧
      incomingHead δ (config (position + 1)) .left = none := by
  rw [stepConfig_is_local]
  exact localStepCell_head_none_iff_no_incoming δ
    (config (position - 1)) (config position) (config (position + 1))

end IMIA.PvsNP
