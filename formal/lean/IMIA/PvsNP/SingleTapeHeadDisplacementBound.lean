import Mathlib
import IMIA.PvsNP.SingleTapeLocalTransition

/-!
# D11-R03: finite head-displacement bound

A single-tape head moves by at most one integer position per transition.
This module isolates the arithmetic consequence for an explicit finite
movement trace: after k moves, the head lies within k cells of its start.

The result is a reusable arithmetic lemma, not yet a theorem extracting the
movement trace from an arbitrary semantic machine execution. That extraction
and the finite/infinite tape correspondence remain separate obligations.
-/

namespace IMIA.PvsNP

/-- The position update associated with one head movement. -/
def moveHeadPosition : HeadMove → ℤ → ℤ
  | .left, position => position - 1
  | .stay, position => position
  | .right, position => position + 1

/-- Each permitted head movement changes the position by at most one. -/
theorem moveHeadPosition_displacement (move : HeadMove) (position : ℤ) :
    -1 ≤ moveHeadPosition move position - position ∧
      moveHeadPosition move position - position ≤ 1 := by
  cases move <;> simp [moveHeadPosition] <;> omega

/-- Execute a finite list of head movements, in list order. -/
def applyHeadMoves : List HeadMove → ℤ → ℤ
  | [], position => position
  | move :: rest, position =>
      applyHeadMoves rest (moveHeadPosition move position)

/-- After k unit head movements, displacement from the initial position
    is bounded in both directions by k. -/
theorem applyHeadMoves_displacement_bound
    (moves : List HeadMove) (start : ℤ) :
    -(moves.length : ℤ) ≤ applyHeadMoves moves start - start ∧
      applyHeadMoves moves start - start ≤ moves.length := by
  induction moves generalizing start with
  | nil =>
      simp [applyHeadMoves]
  | cons move rest ih =>
      have hmove := moveHeadPosition_displacement move start
      have hrest := ih (moveHeadPosition move start)
      have hdecomp :
          applyHeadMoves rest (moveHeadPosition move start) - start =
            (applyHeadMoves rest (moveHeadPosition move start) -
              moveHeadPosition move start) +
              (moveHeadPosition move start - start) := by
        ring
      change
        -( ((move :: rest).length : ℤ)) ≤
            applyHeadMoves rest (moveHeadPosition move start) - start ∧
          applyHeadMoves rest (moveHeadPosition move start) - start ≤
            ((move :: rest).length : ℤ)
      simp only [List.length_cons]
      constructor <;> omega

/-- A window with k cells of margin on either side of the starting head
    contains the head after any trace of at most k unit moves. -/
theorem applyHeadMoves_within_margin
    (moves : List HeadMove) (start : ℤ)
    (hleft : -(moves.length : ℤ) ≤ applyHeadMoves moves start - start)
    (hright : applyHeadMoves moves start - start ≤ moves.length) :
    start - moves.length ≤ applyHeadMoves moves start ∧
      applyHeadMoves moves start ≤ start + moves.length := by
  constructor <;> omega

end IMIA.PvsNP
