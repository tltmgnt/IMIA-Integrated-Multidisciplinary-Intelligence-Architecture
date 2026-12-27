import IMIA.PvsNP.SingleTapeInitialClearanceCorrespondence

/-!
# D11-R04: derive finite-window safety from input support

The initial-clearance correspondence previously required the finite-window
boundary cells to be blank as separate hypotheses. This module derives those
facts from a standard finite-input-support condition: the initial tape is
blank outside an interval containing the input and the initial head.

The window is placed with a horizon-dependent margin around that support.
The resulting theorem supplies the initial boundary blankness and head
clearance obligations to the existing multi-layer correspondence theorem.
-/

namespace IMIA.PvsNP

/-- If the initial tape is blank outside its finite input-support interval,
and the finite window has a horizon-sized margin around that interval, then
the finite-window trajectory agrees with the unrestricted semantic
trajectory throughout the declared horizon. The initial finite window is
the actual restriction of the initial semantic configuration; its boundary
blankness is derived rather than assumed. -/
theorem iterateFiniteWindow_eq_semantic_restriction_of_input_support
    {Q Γ : Type} [Nonempty Q]
    (width horizon : ℕ) (origin inputLeft inputRight : ℤ)
    (δ : TMTransition Q Γ) (blank : TMCell Q Γ)
    (frame : SemanticHeadFrame Q Γ)
    (hwidth : 3 ≤ width)
    (hblank : blank.head = none)
    (hinputBlank : ∀ position : ℤ,
      position < inputLeft ∨ inputRight < position →
        frame.config position = blank)
    (hheadSupport : inputLeft ≤ frame.position ∧
      frame.position ≤ inputRight)
    (hleftMargin : origin + (horizon : ℤ) + 2 ≤ inputLeft)
    (hrightMargin : inputRight + (horizon : ℤ) + 1 <
      origin + (width : ℤ) - 3) :
    ∀ k, k ≤ horizon →
      (∀ position,
        iterateFiniteWindow width δ blank k
          (finiteWindowSlice origin frame.config width) position =
          finiteWindowSlice origin
            (iterateSemanticHeadFrameForward δ k frame).config
            width position) ∧
      iterateFiniteWindow width δ blank k
        (finiteWindowSlice origin frame.config width)
        ⟨0, by omega⟩ = blank ∧
      iterateFiniteWindow width δ blank k
        (finiteWindowSlice origin frame.config width)
        ⟨width - 1, by omega⟩ = blank := by
  let initial := finiteWindowSlice origin frame.config width
  have hleftBlank : initial ⟨0, by omega⟩ = blank := by
    have houtside := hinputBlank origin (Or.inl (by omega))
    simpa [initial, finiteWindowSlice] using houtside
  have hrightBlank :
      initial ⟨width - 1, by omega⟩ = blank := by
    have hedge : inputRight < origin + (width : ℤ) - 1 := by omega
    have houtside := hinputBlank
      (origin + (width : ℤ) - 1) (Or.inr hedge)
    convert houtside using 1 <;>
      simp [initial, finiteWindowSlice] <;> congr 1 <;> omega
  have hleftClear :
      origin + (horizon : ℤ) + 2 ≤ frame.position := by
    omega
  have hrightClear :
      frame.position + (horizon : ℤ) + 1 <
        origin + (width : ℤ) - 3 := by
    omega
  exact iterateFiniteWindow_eq_semantic_restriction_of_initial_clearance
    width horizon origin δ blank initial frame hwidth hblank
    (by intro position; rfl) hleftBlank hrightBlank
    hleftClear hrightClear

end IMIA.PvsNP
