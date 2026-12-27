import IMIA.PvsNP.SingleTapeFiniteWindowBoundaryStability
import IMIA.PvsNP.SingleTapeFiniteWindowRestriction
import IMIA.PvsNP.SingleTapeTrajectoryExteriorBlankness

/-!
# D11-R03: semantic head separation protects finite-window boundaries

These lemmas connect the finite-window boundary rule to the unique-head
semantic frame. The one-step correspondence theorem combines strict-interior
restriction with explicit boundary blankness and head-clearance assumptions.
It is the local induction step for a later multi-layer correspondence proof.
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
  exact finiteWindowStep_preserves_blank_left_boundary
    width δ blank cells hwidth hblank hcenter hneighborFree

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
  exact finiteWindowStep_preserves_blank_right_boundary
    width δ blank cells hwidth hblank hcenter hneighborFree

/-- If a finite layer is the exact restriction of a semantic configuration,
and both finite boundary cells are blank with the semantic head separated
from their two-cell neighborhoods, then one finite-window update agrees
with the infinite semantic update at every cell in the window.

This is a one-step correspondence theorem. Its hypotheses must be
re-established at each layer before it can be iterated. -/
theorem finiteWindowStep_eq_stepConfig_of_layer_agreement
    {Q Γ : Type} [Nonempty Q]
    (width : ℕ) (origin : ℤ)
    (δ : TMTransition Q Γ) (blank : TMCell Q Γ)
    (cells : Fin width → TMCell Q Γ)
    (frame : SemanticHeadFrame Q Γ)
    (hwidth : 2 ≤ width)
    (hblank : blank.head = none)
    (hleftBlank : cells ⟨0, by omega⟩ = blank)
    (hrightBlank : cells ⟨width - 1, by omega⟩ = blank)
    (hlayer : ∀ position,
      cells position = finiteWindowSlice origin frame.config width position)
    (hleftClear : origin + 1 < frame.position)
    (hrightClear : frame.position + 1 <
      origin + (width : ℤ) - 2) :
    ∀ position,
      finiteWindowStep width δ blank cells position =
        stepConfig δ frame.config (origin + (position.val : ℤ)) := by
  intro position
  by_cases hleft : position.val = 0
  · have hposition : position = ⟨0, by omega⟩ := Fin.ext hleft
    rw [hposition]
    have hcenterMatch :
        cells ⟨0, by omega⟩ = frame.config origin := by
      simpa [finiteWindowSlice] using hlayer ⟨0, by omega⟩
    have hneighborMatch :
        cells ⟨1, by omega⟩ = frame.config (origin + 1) := by
      simpa [finiteWindowSlice] using hlayer ⟨1, by omega⟩
    have hfinite :=
      finiteWindowStep_preserves_blank_left_of_semantic_frame
        width origin δ blank cells frame hwidth hblank hleftBlank
        hcenterMatch hneighborMatch hleftClear
    have hinitial : frame.config origin = blank :=
      hcenterMatch.symm.trans hleftBlank
    have hinfinite :=
      stepConfig_preserves_blank_of_head_distance_gt_one
        δ frame origin blank hinitial (Or.inr (by omega))
    simpa using hfinite.trans hinfinite.symm
  · by_cases hright : position.val + 1 < width
    · have hcells :
          cells = finiteWindowSlice origin frame.config width :=
        funext hlayer
      rw [hcells]
      exact finiteWindowStep_slice_eq_stepConfig
        width origin δ blank frame.config position hleft hright
    · have hpos : position.val < width := position.isLt
      have hval : position.val = width - 1 := by omega
      have hposition : position = ⟨width - 1, by omega⟩ :=
        Fin.ext hval
      rw [hposition]
      have hcenterMatch :
          cells ⟨width - 1, by omega⟩ =
            frame.config (origin + (width : ℤ) - 1) := by
        convert hlayer ⟨width - 1, by omega⟩ using 1 <;>
          simp only [finiteWindowSlice, Fin.val_mk] <;>
          congr 1 <;> omega
      have hneighborMatch :
          cells ⟨width - 2, by omega⟩ =
            frame.config (origin + (width : ℤ) - 2) := by
        convert hlayer ⟨width - 2, by omega⟩ using 1 <;>
          simp only [finiteWindowSlice, Fin.val_mk] <;>
          congr 1 <;> omega
      have hfinite :=
        finiteWindowStep_preserves_blank_right_of_semantic_frame
          width origin δ blank cells frame hwidth hblank hrightBlank
          hcenterMatch hneighborMatch (by omega)
      have hinitial :
          frame.config (origin + (width : ℤ) - 1) = blank :=
        hcenterMatch.symm.trans hrightBlank
      have hinfinite :=
        stepConfig_preserves_blank_of_head_distance_gt_one
          δ frame (origin + (width : ℤ) - 1) blank hinitial
          (Or.inl (by omega))
      have hcenterCoord :
          origin + ((width - 1 : ℕ) : ℤ) =
            origin + (width : ℤ) - 1 := by
        omega
      simpa [hcenterCoord] using hfinite.trans hinfinite.symm

end IMIA.PvsNP
