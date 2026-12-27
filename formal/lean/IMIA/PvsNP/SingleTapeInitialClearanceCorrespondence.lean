import IMIA.PvsNP.SingleTapeMultiLayerWindowCorrespondence

/-!
# D11-R03: derive finite-window invariants from initial clearance

This module strengthens the conditional multi-layer correspondence result.
It tracks layer agreement and finite boundary blankness together by induction.
The initial head-clearance margins ensure the semantic head cannot enter
either boundary neighborhood during the declared horizon.
-/ 

namespace IMIA.PvsNP

/-- Initial clearance sufficient to keep the head outside the two-cell
boundary neighborhoods for every prefix of the declared horizon. -/
theorem iterateFiniteWindow_eq_semantic_restriction_of_initial_clearance
    {Q Γ : Type} [Nonempty Q]
    (width horizon : ℕ) (origin : ℤ)
    (δ : TMTransition Q Γ) (blank : TMCell Q Γ)
    (initial : Fin width → TMCell Q Γ)
    (frame : SemanticHeadFrame Q Γ)
    (hwidth : 3 ≤ width)
    (hblank : blank.head = none)
    (hinitial : ∀ position,
      initial position = finiteWindowSlice origin frame.config width position)
    (hleftBlank : initial ⟨0, by omega⟩ = blank)
    (hrightBlank : initial ⟨width - 1, by omega⟩ = blank)
    (hleftClear : origin + (horizon : ℤ) + 2 ≤ frame.position)
    (hrightClear : frame.position + (horizon : ℤ) + 1 <
      origin + (width : ℤ) - 3) :
    ∀ k, k ≤ horizon →
      (∀ position,
        iterateFiniteWindow width δ blank k initial position =
          finiteWindowSlice origin
            (iterateSemanticHeadFrameForward δ k frame).config width position) ∧
      iterateFiniteWindow width δ blank k initial ⟨0, by omega⟩ = blank ∧
      iterateFiniteWindow width δ blank k initial ⟨width - 1, by omega⟩ = blank := by
  have hleftSemanticBlank : frame.config origin = blank := by
    have h := (hinitial ⟨0, by omega⟩).symm.trans hleftBlank
    simpa [finiteWindowSlice] using h
  have hrightSemanticBlank :
      frame.config (origin + (width : ℤ) - 1) = blank := by
    have h := (hinitial ⟨width - 1, by omega⟩).symm.trans hrightBlank
    convert h using 1 <;>
      simp only [finiteWindowSlice, Fin.val_mk] <;>
      congr 1 <;> omega
  intro k
  induction k with
  | zero =>
      intro hk
      refine ⟨?_, ?_, ?_⟩
      · intro position
        simpa [iterateFiniteWindow, iterateSemanticHeadFrameForward] using
          hinitial position
      · simpa [iterateFiniteWindow] using hleftBlank
      · simpa [iterateFiniteWindow] using hrightBlank
  | succ k ih =>
      intro hk
      have hk' : k ≤ horizon := by omega
      have hprev := ih hk'
      have hdisp := iterateSemanticHeadFrameForward_displacement_bound δ k frame
      let hframe := iterateSemanticHeadFrameForward δ k frame
      have hleftHead : origin + 1 < hframe.position := by
        dsimp [hframe]
        omega
      have hrightHead : hframe.position + 1 <
          origin + (width : ℤ) - 2 := by
        dsimp [hframe]
        omega
      have hleftNow : frame.config origin = blank := hleftSemanticBlank
      have hrightNow :
          frame.config (origin + (width : ℤ) - 1) = blank :=
        hrightSemanticBlank
      have hleftFar : origin < frame.position - (k : ℤ) - 1 := by
        omega
      have hrightFar :
          frame.position + (k : ℤ) + 1 <
            origin + (width : ℤ) - 1 := by
        omega
      have hleftTrajectory :=
        iterateSemanticHeadFrameForward_preserves_blank_left
          δ k frame origin blank hleftNow hleftFar
      have hrightTrajectory :=
        iterateSemanticHeadFrameForward_preserves_blank_right
          δ k frame (origin + (width : ℤ) - 1) blank hrightNow hrightFar
      have hleftFinite :
          iterateFiniteWindow width δ blank k initial ⟨0, by omega⟩ = blank := by
        calc
          iterateFiniteWindow width δ blank k initial ⟨0, by omega⟩ =
              finiteWindowSlice origin hframe.config width ⟨0, by omega⟩ :=
            hprev.1 ⟨0, by omega⟩
          _ = blank := by simpa [finiteWindowSlice, hleftTrajectory]
      have hrightFinite :
          iterateFiniteWindow width δ blank k initial ⟨width - 1, by omega⟩ =
            blank := by
        calc
          iterateFiniteWindow width δ blank k initial ⟨width - 1, by omega⟩ =
              finiteWindowSlice origin hframe.config width ⟨width - 1, by omega⟩ :=
            hprev.1 ⟨width - 1, by omega⟩
          _ = blank := by
            convert hrightTrajectory using 1 <;>
              simp [finiteWindowSlice] <;> congr 1 <;> omega
      have honeStep :=
        finiteWindowStep_eq_stepConfig_of_layer_agreement
          width origin δ blank
          (iterateFiniteWindow width δ blank k initial) hframe
          (by omega) hblank hleftFinite hrightFinite
          hprev.1 hleftHead hrightHead
      have hnextAgreement : ∀ position,
          iterateFiniteWindow width δ blank (k + 1) initial position =
            finiteWindowSlice origin
              (iterateSemanticHeadFrameForward δ (k + 1) frame).config
              width position := by
        intro position
        change finiteWindowStep width δ blank
            (iterateFiniteWindow width δ blank k initial) position =
          finiteWindowSlice origin
            (iterateSemanticHeadFrameForward δ (k + 1) frame).config
            width position
        rw [honeStep position]
        simp [finiteWindowSlice, hframe, iterateSemanticHeadFrameForward,
          advanceSemanticHeadFrame]
      have hleftNext :=
        finiteWindowStep_preserves_blank_left_of_semantic_frame
          width origin δ blank
          (iterateFiniteWindow width δ blank k initial) hframe
          (by omega) hblank hleftFinite
          (by simpa [finiteWindowSlice] using hprev.1 ⟨0, by omega⟩)
          (by simpa [finiteWindowSlice] using hprev.1 ⟨1, by omega⟩)
          hleftHead
      have hrightNext :=
        finiteWindowStep_preserves_blank_right_of_semantic_frame
          width origin δ blank
          (iterateFiniteWindow width δ blank k initial) hframe
          (by omega) hblank hrightFinite
          (by
            convert hprev.1 ⟨width - 1, by omega⟩ using 1 <;>
              simp [finiteWindowSlice] <;> congr 1 <;> omega)
          (by
            convert hprev.1 ⟨width - 2, by omega⟩ using 1 <;>
              simp [finiteWindowSlice] <;> congr 1 <;> omega)
          (by omega)
      refine ⟨hnextAgreement, ?_, ?_⟩
      · simpa [iterateFiniteWindow] using hleftNext
      · simpa [iterateFiniteWindow] using hrightNext

end IMIA.PvsNP
