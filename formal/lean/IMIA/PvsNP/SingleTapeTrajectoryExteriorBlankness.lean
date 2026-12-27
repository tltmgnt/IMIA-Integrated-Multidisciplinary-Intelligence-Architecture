import IMIA.PvsNP.SingleTapeSemanticHeadDistanceStability

/-!
# D11-R03: exterior blankness along semantic trajectories

This module composes one-step semantic head-distance stability with an
execution-indexed head-displacement bound. It proves that a cell initially
blank and strictly beyond the reachable head region remains blank throughout
the actual semantic trajectory.
-/

namespace IMIA.PvsNP

/-- Execute n actual semantic transitions in chronological order. -/
noncomputable def iterateSemanticHeadFrameForward {Q Γ : Type} [Nonempty Q]
    (δ : TMTransition Q Γ) :
    ℕ → SemanticHeadFrame Q Γ → SemanticHeadFrame Q Γ
  | 0, frame => frame
  | n + 1, frame =>
      advanceSemanticHeadFrame δ
        (iterateSemanticHeadFrameForward δ n frame)

/-- The chronological semantic trajectory has at most n units of head
displacement after n transitions. -/
theorem iterateSemanticHeadFrameForward_displacement_bound
    {Q Γ : Type} [Nonempty Q]
    (δ : TMTransition Q Γ) (n : ℕ)
    (frame : SemanticHeadFrame Q Γ) :
    -(n : ℤ) ≤
        (iterateSemanticHeadFrameForward δ n frame).position -
          frame.position ∧
      (iterateSemanticHeadFrameForward δ n frame).position -
          frame.position ≤ (n : ℤ) := by
  induction n generalizing frame with
  | zero =>
      simp [iterateSemanticHeadFrameForward]
  | succ n ih =>
      let prev := iterateSemanticHeadFrameForward δ n frame
      have hprev := ih frame
      have hprevBound :
          -(n : ℤ) ≤ prev.position - frame.position ∧
            prev.position - frame.position ≤ (n : ℤ) := by
        simpa [prev] using hprev
      have hmove := moveHeadPosition_displacement
        (δ prev.state (prev.config prev.position).symbol).move
        prev.position
      have hnext :
          (advanceSemanticHeadFrame δ prev).position =
            moveHeadPosition
              (δ prev.state (prev.config prev.position).symbol).move
              prev.position := rfl
      have hdecomp :
          (advanceSemanticHeadFrame δ prev).position - frame.position =
            ((advanceSemanticHeadFrame δ prev).position - prev.position) +
              (prev.position - frame.position) := by
        ring
      change
        -((n + 1 : ℕ) : ℤ) ≤
            (advanceSemanticHeadFrame δ prev).position - frame.position ∧
          (advanceSemanticHeadFrame δ prev).position - frame.position ≤
            ((n + 1 : ℕ) : ℤ)
      rw [hdecomp, hnext]
      constructor <;> omega

/-- An initially blank cell more than n+1 positions to the right of the
initial head remains blank after n actual semantic transitions. -/
theorem iterateSemanticHeadFrameForward_preserves_blank_right
    {Q Γ : Type} [Nonempty Q]
    (δ : TMTransition Q Γ) (n : ℕ)
    (frame : SemanticHeadFrame Q Γ)
    (position : ℤ) (blank : TMCell Q Γ)
    (hblank : frame.config position = blank)
    (hfar : frame.position + (n : ℤ) + 1 < position) :
    (iterateSemanticHeadFrameForward δ n frame).config position = blank := by
  induction n generalizing frame with
  | zero =>
      simpa [iterateSemanticHeadFrameForward] using hblank
  | succ n ih =>
      let prev := iterateSemanticHeadFrameForward δ n frame
      have hfarPrev : frame.position + (n : ℤ) + 1 < position := by
        omega
      have hprevBlank := ih frame hblank hfarPrev
      have hdisp := iterateSemanticHeadFrameForward_displacement_bound
        δ n frame
      have hdispPrev :
          -(n : ℤ) ≤ prev.position - frame.position ∧
            prev.position - frame.position ≤ (n : ℤ) := by
        simpa [prev] using hdisp
      have hfarHead : prev.position + 1 < position := by
        omega
      have hnextBlank :=
        stepConfig_preserves_blank_of_head_distance_gt_one
          δ prev position blank hprevBlank (Or.inl hfarHead)
      have hnextBlank' :
          (advanceSemanticHeadFrame δ prev).config position = blank := by
        change stepConfig δ prev.config position = blank
        exact hnextBlank
      simpa [iterateSemanticHeadFrameForward, prev] using hnextBlank'

/-- An initially blank cell more than n+1 positions to the left of the
initial head remains blank after n actual semantic transitions. -/
theorem iterateSemanticHeadFrameForward_preserves_blank_left
    {Q Γ : Type} [Nonempty Q]
    (δ : TMTransition Q Γ) (n : ℕ)
    (frame : SemanticHeadFrame Q Γ)
    (position : ℤ) (blank : TMCell Q Γ)
    (hblank : frame.config position = blank)
    (hfar : position < frame.position - (n : ℤ) - 1) :
    (iterateSemanticHeadFrameForward δ n frame).config position = blank := by
  induction n generalizing frame with
  | zero =>
      simpa [iterateSemanticHeadFrameForward] using hblank
  | succ n ih =>
      let prev := iterateSemanticHeadFrameForward δ n frame
      have hfarPrev : position < frame.position - (n : ℤ) - 1 := by
        omega
      have hprevBlank := ih frame hblank hfarPrev
      have hdisp := iterateSemanticHeadFrameForward_displacement_bound
        δ n frame
      have hdispPrev :
          -(n : ℤ) ≤ prev.position - frame.position ∧
            prev.position - frame.position ≤ (n : ℤ) := by
        simpa [prev] using hdisp
      have hfarHead : position < prev.position - 1 := by
        omega
      have hnextBlank :=
        stepConfig_preserves_blank_of_head_distance_gt_one
          δ prev position blank hprevBlank (Or.inr hfarHead)
      have hnextBlank' :
          (advanceSemanticHeadFrame δ prev).config position = blank := by
        change stepConfig δ prev.config position = blank
        exact hnextBlank
      simpa [iterateSemanticHeadFrameForward, prev] using hnextBlank'

/-- Exterior blankness on either side of the initial head is preserved
for the full n-step semantic trajectory. -/
theorem iterateSemanticHeadFrameForward_preserves_exterior_blank
    {Q Γ : Type} [Nonempty Q]
    (δ : TMTransition Q Γ) (n : ℕ)
    (frame : SemanticHeadFrame Q Γ)
    (position : ℤ) (blank : TMCell Q Γ)
    (hblank : frame.config position = blank)
    (hfar : frame.position + (n : ℤ) + 1 < position ∨
      position < frame.position - (n : ℤ) - 1) :
    (iterateSemanticHeadFrameForward δ n frame).config position = blank := by
  rcases hfar with hright | hleft
  · exact iterateSemanticHeadFrameForward_preserves_blank_right
      δ n frame position blank hblank hright
  · exact iterateSemanticHeadFrameForward_preserves_blank_left
      δ n frame position blank hblank hleft

end IMIA.PvsNP
