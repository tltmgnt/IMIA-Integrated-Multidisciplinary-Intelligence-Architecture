import IMIA.PvsNP.SingleTapeSemanticExecutionBound
import IMIA.PvsNP.SingleTapeBoundaryLocalStability

/-!
# D11-R03: semantic head-distance cell stability

A unique semantic head cannot modify a cell outside its immediate
three-cell update neighborhood. This packages the head-free local lemma
with the unique-head witness carried by SemanticHeadFrame.
-/

namespace IMIA.PvsNP

/-- A cell strictly more than one tape position from the unique head is
unchanged by the next semantic transition. -/
theorem stepConfig_eq_config_of_head_distance_gt_one
    {Q Γ : Type} [Nonempty Q]
    (δ : TMTransition Q Γ) (frame : SemanticHeadFrame Q Γ)
    (position : ℤ)
    (hfar : frame.position + 1 < position ∨
      position < frame.position - 1) :
    stepConfig δ frame.config position = frame.config position := by
  apply stepConfig_eq_config_of_head_free_neighborhood
  · apply frame.no_other_head
    omega
  · apply frame.no_other_head
    omega
  · apply frame.no_other_head
    omega

/-- A designated blank cell more than one position from the unique head
remains blank after one actual semantic transition. -/
theorem stepConfig_preserves_blank_of_head_distance_gt_one
    {Q Γ : Type} [Nonempty Q]
    (δ : TMTransition Q Γ) (frame : SemanticHeadFrame Q Γ)
    (position : ℤ) (blank : TMCell Q Γ)
    (hblank : frame.config position = blank)
    (hfar : frame.position + 1 < position ∨
      position < frame.position - 1) :
    stepConfig δ frame.config position = blank := by
  rw [stepConfig_eq_config_of_head_distance_gt_one
    δ frame position hfar]
  exact hblank

end IMIA.PvsNP
