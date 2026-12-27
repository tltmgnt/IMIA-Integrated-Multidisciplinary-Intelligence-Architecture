import IMIA.PvsNP.SingleTapeHeadDisplacementBound
import IMIA.PvsNP.SingleTapeHeadPreservation

/-!
# D11-R03: semantic head-step displacement

This module connects the arithmetic movement function to the actual
single-tape semantic transition. Given a configuration with exactly one
head at a known position, the next configuration has its head at precisely
the destination selected by the transition table.
-/

namespace IMIA.PvsNP

/-- The semantic transition places the unique head at the destination
    dictated by the transition table's left/stay/right action. -/
theorem stepConfig_head_at_move_destination
    {Q Γ : Type} [Nonempty Q]
    (δ : TMTransition Q Γ) (config : TMConfig Q Γ)
    (position : ℤ) (state : Q)
    (hhead : (config position).head = some state)
    (hother : ∀ other, other ≠ position →
      (config other).head = none) :
    (stepConfig δ config
      (moveHeadPosition (δ state (config position).symbol).move position)).head =
        some (δ state (config position).symbol).nextState := by
  let action := δ state (config position).symbol
  cases hmove : action.move with
  | left =>
      have hlocal := localStepCell_head_arrives_from_right δ
        (config (position - 2)) (config (position - 1))
        (config position) state
        (hother (position - 2) (by omega))
        (hother (position - 1) (by omega))
        hhead
        (by simpa [action] using hmove)
      simpa [moveHeadPosition, action, stepConfig_is_local,
        show position - 1 - 1 = position - 2 by omega,
        show position - 1 + 1 = position by omega] using hlocal
  | stay =>
      have hlocal := localStepCell_head_stays_at_center δ
        (config (position - 1)) (config position)
        (config (position + 1)) state
        (hother (position - 1) (by omega))
        hhead
        (hother (position + 1) (by omega))
        (by simpa [action] using hmove)
      simpa [moveHeadPosition, action, stepConfig_is_local] using hlocal
  | right =>
      have hlocal := localStepCell_head_arrives_from_left δ
        (config position) (config (position + 1))
        (config (position + 2)) state
        hhead
        (hother (position + 1) (by omega))
        (hother (position + 2) (by omega))
        (by simpa [action] using hmove)
      simpa [moveHeadPosition, action, stepConfig_is_local,
        show position + 1 - 1 = position by omega,
        show position + 1 + 1 = position + 2 by omega] using hlocal

/-- The semantic one-step displacement is bounded by one cell. -/
theorem stepConfig_head_displacement_at_most_one
    {Q Γ : Type} [Nonempty Q]
    (δ : TMTransition Q Γ) (config : TMConfig Q Γ)
    (position : ℤ) (state : Q)
    (hhead : (config position).head = some state)
    (hother : ∀ other, other ≠ position →
      (config other).head = none) :
    -1 ≤ moveHeadPosition (δ state (config position).symbol).move position
        - position ∧
      moveHeadPosition (δ state (config position).symbol).move position
        - position ≤ 1 := by
  exact moveHeadPosition_displacement
    (δ state (config position).symbol).move position

end IMIA.PvsNP
