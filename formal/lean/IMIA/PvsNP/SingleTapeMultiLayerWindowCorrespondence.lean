import IMIA.PvsNP.SingleTapeSemanticBoundaryPreservation

/-!
# D11-R03: multi-layer finite-window / infinite-tape correspondence

This module iterates the proved whole-window one-step correspondence. The
boundary-blank and head-clearance invariants are explicit hypotheses at
every transition; this theorem does not silently assume they follow from
initialization.
-/

namespace IMIA.PvsNP

/-- Apply the finite-window transition synchronously for n layers. -/
noncomputable def iterateFiniteWindow {Q Γ : Type}
    (width : ℕ) (δ : TMTransition Q Γ) (blank : TMCell Q Γ) :
    ℕ → (Fin width → TMCell Q Γ) → (Fin width → TMCell Q Γ)
  | 0, cells => cells
  | n + 1, cells =>
      finiteWindowStep width δ blank
        (iterateFiniteWindow width δ blank n cells)

/-- If each pre-transition finite layer has blank boundary cells and its
semantic head is sufficiently separated from both boundaries, then exact
initial restriction agreement propagates through all n finite-window
layers. The invariant obligations are stated for every layer explicitly. -/
theorem iterateFiniteWindow_eq_semantic_restriction
    {Q Γ : Type} [Nonempty Q]
    (width : ℕ) (origin : ℤ)
    (δ : TMTransition Q Γ) (blank : TMCell Q Γ)
    (n : ℕ) (initial : Fin width → TMCell Q Γ)
    (frame : SemanticHeadFrame Q Γ)
    (hwidth : 2 ≤ width)
    (hblank : blank.head = none)
    (hinitial : ∀ position,
      initial position = finiteWindowSlice origin frame.config width position)
    (hboundary : ∀ k, k < n →
      (iterateFiniteWindow width δ blank k initial) ⟨0, by omega⟩ = blank ∧
      (iterateFiniteWindow width δ blank k initial) ⟨width - 1, by omega⟩ = blank)
    (hclear : ∀ k, k < n →
      origin + 1 <
          (iterateSemanticHeadFrameForward δ k frame).position ∧
        (iterateSemanticHeadFrameForward δ k frame).position + 1 <
          origin + (width : ℤ) - 2) :
    ∀ position,
      iterateFiniteWindow width δ blank n initial position =
        finiteWindowSlice origin
          (iterateSemanticHeadFrameForward δ n frame).config width position := by
  induction n with
  | zero =>
      intro position
      simpa [iterateFiniteWindow, iterateSemanticHeadFrameForward] using
        hinitial position
  | succ n ih =>
      have hprev := ih
        (fun position => hinitial position)
        (fun k hk => hboundary k (by omega))
        (fun k hk => hclear k (by omega))
      have hleft := (hboundary n (by omega)).1
      have hright := (hboundary n (by omega)).2
      have hmargin := hclear n (by omega)
      have honeStep :=
        finiteWindowStep_eq_stepConfig_of_layer_agreement
          width origin δ blank
          (iterateFiniteWindow width δ blank n initial)
          (iterateSemanticHeadFrameForward δ n frame)
          hwidth hblank hleft hright
          (fun position => hprev position)
          hmargin.1 hmargin.2
      intro position
      have hupdate := honeStep position
      change
        finiteWindowStep width δ blank
          (iterateFiniteWindow width δ blank n initial) position =
          finiteWindowSlice origin
            (iterateSemanticHeadFrameForward δ (n + 1) frame).config
            width position
      rw [hupdate]
      simp [finiteWindowSlice, iterateSemanticHeadFrameForward,
        advanceSemanticHeadFrame]

end IMIA.PvsNP
