import IMIA.PvsNP.SingleTapeHeadExclusion

/-!
# D11-R03: local head-source characterization

A next-cell head marker must originate in its three-cell dependency window.
This packages the exclusion result as a source-locality theorem for later
global destination and uniqueness proofs.
-/

namespace IMIA.PvsNP

/-- Any head marker in the updated center cell requires a head marker in at
least one of the three source cells. -/
theorem localStepCell_head_has_source
    {Q Γ : Type} (δ : TMTransition Q Γ)
    (left center right : TMCell Q Γ)
    (houtput : (localStepCell δ left center right).head ≠ none) :
    left.head ≠ none ∨ center.head ≠ none ∨ right.head ≠ none := by
  by_contra hsource
  push_neg at hsource
  obtain ⟨hleft, hcenter, hright⟩ := hsource
  have hnone := localStepCell_head_none_of_no_heads
    δ left center right hleft hcenter hright
  exact houtput hnone

/-- A head marker in the updated global configuration can only originate
from the previous configuration's three-cell window. -/
theorem stepConfig_head_has_source
    {Q Γ : Type} (δ : TMTransition Q Γ)
    (config : TMConfig Q Γ) (position : ℤ)
    (houtput : (stepConfig δ config position).head ≠ none) :
    (config (position - 1)).head ≠ none ∨
    (config position).head ≠ none ∨
    (config (position + 1)).head ≠ none := by
  rw [stepConfig_is_local] at houtput
  exact localStepCell_head_has_source δ
    (config (position - 1)) (config position) (config (position + 1))
    houtput

end IMIA.PvsNP
