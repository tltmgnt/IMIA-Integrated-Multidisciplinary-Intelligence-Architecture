import IMIA.PvsNP.SingleTapeLocalTransition

/-!
# D11-R03: local head-exclusion lemmas

These lemmas isolate the negative half of the global head-preservation proof:
a next cell cannot contain a head when none of its three source cells does.
They do not yet prove the positive destination case or global uniqueness.
-/ 

namespace IMIA.PvsNP

/-- If all three source cells are head-free, the local update is head-free. -/
theorem localStepCell_head_none_of_no_heads
    {Q Γ : Type} (δ : TMTransition Q Γ)
    (left center right : TMCell Q Γ)
    (hleft : left.head = none)
    (hcenter : center.head = none)
    (hright : right.head = none) :
    (localStepCell δ left center right).head = none := by
  simp [localStepCell, incomingHead, firstHead, hleft, hcenter, hright]

/-- The global update at a position is head-free whenever its complete
three-cell dependency window is head-free. -/
theorem stepConfig_head_none_of_no_heads
    {Q Γ : Type} (δ : TMTransition Q Γ)
    (config : TMConfig Q Γ) (position : ℤ)
    (hleft : (config (position - 1)).head = none)
    (hcenter : (config position).head = none)
    (hright : (config (position + 1)).head = none) :
    (stepConfig δ config position).head = none := by
  rw [stepConfig_is_local]
  exact localStepCell_head_none_of_no_heads δ
    (config (position - 1)) (config position) (config (position + 1))
    hleft hcenter hright

end IMIA.PvsNP
