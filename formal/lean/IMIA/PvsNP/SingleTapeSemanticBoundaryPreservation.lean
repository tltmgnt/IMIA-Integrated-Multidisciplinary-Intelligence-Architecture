import IMIA.PvsNP.SingleTapeFiniteWindowBoundaryStability
import IMIA.PvsNP.SingleTapeTrajectoryExteriorBlankness

/-!
# D11-R03: semantic head separation protects finite-window boundaries

These lemmas connect the finite-window boundary rule to the unique-head
semantic frame. If the finite boundary cell and its adjacent in-window
cell agree with the infinite configuration, and the unique head is farther
than one cell from the boundary, then the finite boundary update preserves
the designated blank cell.

The hypotheses deliberately include the two-cell agreement needed to
transfer head-freeness from the semantic frame to the finite layer.
-/

namespace IMIA.PvsNP

/-- The left finite-window boundary remains blank when its two in-window
source cells agree with the semantic configuration and the semantic head
lies strictly to their right. -/
theorem finiteWindowStep_preserves_blank_left_of_semantic_frame
    {Q Γ : Type} [Nonempty Q] (width : ℕ) (origin : ℤ)
    (δ : TMTransition Q Γ) (blank : TMCell Q Γ)
    (cells : Fin width → TMCell Q Γ)
    (frame : SemanticHeadFrame Q Γ)
    (hwidth : 2 ≤ width)
    (hblank : blank.head = none)
    (hcenter : cells ⟨0, by omega⟩ = blank)
    (hcenterMatch : cells ⟨0, by omega⟩ = frame.config origin)
    (hneighborMatch : cells ⟨1, by omega⟩ = frame.config (origin + 1))
    (hhead : origin + 1 < frame.position) :
    finiteWindowStep width δ blank cells ⟨0, by omega⟩ = blank := by
  have hcenterFree : (cells ⟨0, by omega⟩).head = none := by
    rw [hcenterMatch]
    exact frame.no_other_head origin (by omega)
  have hneighborFree : (cells ⟨1, by omega⟩).head = none := by
    rw [hneighborMatch]
    exact frame.no_other_head (origin + 1) (by omega)
  have hlocal := localStepCell_eq_center_of_head_free δ
    blank (cells ⟨0, by omega⟩) (cells ⟨1, by omega⟩)
    hblank (by simpa [hcenter] using hblank) hneighborFree
  simpa [finiteWindowStep, finiteWindowLeft, finiteWindowRight, hwidth] using
    (show localStepCell δ blank (cells ⟨0, by omega⟩)
      (cells ⟨1, by omega⟩) = blank by
        simpa [hcenter] using hlocal)

/-- The right finite-window boundary remains blank when its two in-window
source cells agree with the semantic configuration and the semantic head
lies strictly to their left. -/
theorem finiteWindowStep_preserves_blank_right_of_semantic_frame
    {Q Γ : Type} [Nonempty Q] (width : ℕ) (origin : ℤ)
    (δ : TMTransition Q Γ) (blank : TMCell Q Γ)
    (cells : Fin width → TMCell Q Γ)
    (frame : SemanticHeadFrame Q Γ)
    (hwidth : 2 ≤ width)
    (hblank : blank.head = none)
    (hcenter : cells ⟨width - 1, by omega⟩ = blank)
    (hcenterMatch : cells ⟨width - 1, by omega⟩ =
      frame.config (origin + (width : ℤ) - 1))
    (hneighborMatch : cells ⟨width - 2, by omega⟩ =
      frame.config (origin + (width : ℤ) - 2))
    (hhead : frame.position + 1 < origin + (width : ℤ) - 1) :
    finiteWindowStep width δ blank cells ⟨width - 1, by omega⟩ = blank := by
  have hcenterFree :
      (cells ⟨width - 1, by omega⟩).head = none := by
    rw [hcenterMatch]
    exact frame.no_other_head (origin + (width : ℤ) - 1) (by omega)
  have hneighborFree :
      (cells ⟨width - 2, by omega⟩).head = none := by
    rw [hneighborMatch]
    exact frame.no_other_head (origin + (width : ℤ) - 2) (by omega)
  have hlocal := localStepCell_eq_center_of_head_free δ
    (cells ⟨width - 2, by omega⟩)
    (cells ⟨width - 1, by omega⟩) blank
    hneighborFree (by simpa [hcenter] using hblank) hblank
  simpa [finiteWindowStep, finiteWindowLeft, finiteWindowRight, hwidth] using
    (show localStepCell δ (cells ⟨width - 2, by omega⟩)
      (cells ⟨width - 1, by omega⟩) blank = blank by
        simpa [hcenter] using hlocal)

end IMIA.PvsNP
