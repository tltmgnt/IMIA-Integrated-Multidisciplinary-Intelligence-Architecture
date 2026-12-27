import IMIA.PvsNP.SingleTapeIncomingHeadExclusivity

/-!
# D11-R03: preservation of the global exactly-one-head invariant

For a deterministic single-tape transition, the unique head moves to exactly
one adjacent-or-current position. Every other output cell is head-free.
-/

namespace IMIA.PvsNP

/-- The step preserves the global exactly-one-head invariant. -/
theorem stepConfig_preserves_exactly_one_head
    {Q Γ : Type} [Nonempty Q] (δ : TMTransition Q Γ)
    (config : TMConfig Q Γ)
    (hunique : HasExactlyOneHead config) :
    HasExactlyOneHead (stepConfig δ config) := by
  rcases hunique with ⟨headPosition, headState, hhead, hother⟩
  let action := δ headState (config headPosition).symbol
  cases hmove : action.move with
  | left =>
      refine ⟨headPosition - 1, action.nextState, ?_, ?_⟩
      · rw [stepConfig_is_local]
        simpa only [show headPosition - 1 - 1 = headPosition - 2 by omega,
          show headPosition - 1 + 1 = headPosition by omega, action] using
          (localStepCell_head_arrives_from_right δ
            (config (headPosition - 2)) (config (headPosition - 1))
            (config headPosition) headState
            (hother (headPosition - 2) (by omega))
            (hother (headPosition - 1) (by omega))
            hhead (by simpa [action] using hmove))
      · intro other hne
        rw [stepConfig_head_none_iff_no_incoming]
        have hleft : incomingHead δ (config (other - 1)) .right = none := by
          by_cases heq : other - 1 = headPosition
          · subst headPosition
            simp [incomingHead, hhead, action, hmove]
          · have hn := hother (other - 1) heq
            simp [incomingHead, hn]
        have hcenter : incomingHead δ (config other) .stay = none := by
          by_cases heq : other = headPosition
          · subst headPosition
            simp [incomingHead, hhead, action, hmove]
          · have hn := hother other heq
            simp [incomingHead, hn]
        have hright : incomingHead δ (config (other + 1)) .left = none := by
          by_cases heq : other + 1 = headPosition
          · have htarget : other = headPosition - 1 := by omega
            exact False.elim (hne htarget)
          · have hn := hother (other + 1) heq
            simp [incomingHead, hn]
        exact ⟨hleft, hcenter, hright⟩
  | stay =>
      refine ⟨headPosition, action.nextState, ?_, ?_⟩
      · rw [stepConfig_is_local]
        exact localStepCell_head_stays_at_center δ
          (config (headPosition - 1)) (config headPosition)
          (config (headPosition + 1)) headState
          (hother (headPosition - 1) (by omega)) hhead
          (hother (headPosition + 1) (by omega))
          (by simpa [action] using hmove)
      · intro other hne
        rw [stepConfig_head_none_iff_no_incoming]
        have hleft : incomingHead δ (config (other - 1)) .right = none := by
          by_cases heq : other - 1 = headPosition
          · subst headPosition
            simp [incomingHead, hhead, action, hmove]
          · have hn := hother (other - 1) heq
            simp [incomingHead, hn]
        have hcenter : incomingHead δ (config other) .stay = none := by
          by_cases heq : other = headPosition
          · subst headPosition
            simp [incomingHead, hhead, action, hmove]
          · have hn := hother other heq
            simp [incomingHead, hn]
        have hright : incomingHead δ (config (other + 1)) .left = none := by
          by_cases heq : other + 1 = headPosition
          · subst headPosition
            simp [incomingHead, hhead, action, hmove]
          · have hn := hother (other + 1) heq
            simp [incomingHead, hn]
        exact ⟨hleft, hcenter, hright⟩
  | right =>
      refine ⟨headPosition + 1, action.nextState, ?_, ?_⟩
      · rw [stepConfig_is_local]
        simpa only [show headPosition + 1 - 1 = headPosition by omega,
          show headPosition + 1 + 1 = headPosition + 2 by omega, action] using
          (localStepCell_head_arrives_from_left δ
            (config headPosition) (config (headPosition + 1))
            (config (headPosition + 2)) headState
            hhead (hother (headPosition + 1) (by omega))
            (hother (headPosition + 2) (by omega))
            (by simpa [action] using hmove))
      · intro other hne
        rw [stepConfig_head_none_iff_no_incoming]
        have hleft : incomingHead δ (config (other - 1)) .right = none := by
          by_cases heq : other - 1 = headPosition
          · have htarget : other = headPosition + 1 := by omega
            exact False.elim (hne htarget)
          · have hn := hother (other - 1) heq
            simp [incomingHead, hn]
        have hcenter : incomingHead δ (config other) .stay = none := by
          by_cases heq : other = headPosition
          · subst headPosition
            simp [incomingHead, hhead, action, hmove]
          · have hn := hother other heq
            simp [incomingHead, hn]
        have hright : incomingHead δ (config (other + 1)) .left = none := by
          by_cases heq : other + 1 = headPosition
          · subst headPosition
            simp [incomingHead, hhead, action, hmove]
          · have hn := hother (other + 1) heq
            simp [incomingHead, hn]
        exact ⟨hleft, hcenter, hright⟩

end IMIA.PvsNP
