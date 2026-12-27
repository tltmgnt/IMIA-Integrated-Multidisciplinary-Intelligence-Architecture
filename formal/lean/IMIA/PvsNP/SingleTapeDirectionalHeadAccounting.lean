import IMIA.PvsNP.SingleTapeHeadSourceCharacterization

/-!
# D11-R03: directional accounting for local head sources

When exactly one of the three source cells contains the head, the updated
center cell receives that head marker exactly when the source transition
moves toward the center. These three equations account for all directions
and retain the non-arrival cases explicitly.

This is a local semantic theorem. It does not yet establish preservation of
the global exactly-one-head invariant on the unbounded tape.
-/

namespace IMIA.PvsNP

/-- With the sole source head on the left, the updated center receives its
state exactly when the source transition moves right. -/
theorem localStepCell_head_from_left_iff_direction
    {Q Γ : Type} (δ : TMTransition Q Γ)
    (left center right : TMCell Q Γ) (q : Q)
    (hleft : left.head = some q)
    (hcenter : center.head = none)
    (hright : right.head = none) :
    (localStepCell δ left center right).head =
      if (δ q left.symbol).move = .right
      then some (δ q left.symbol).nextState else none := by
  by_cases hmove : (δ q left.symbol).move = .right
  · simp [localStepCell, incomingHead, firstHead, hleft, hcenter, hright, hmove]
  · simp [localStepCell, incomingHead, firstHead, hleft, hcenter, hright, hmove]

/-- With the sole source head at the center, the updated center retains its
state exactly when the source transition stays. -/
theorem localStepCell_head_from_center_iff_direction
    {Q Γ : Type} (δ : TMTransition Q Γ)
    (left center right : TMCell Q Γ) (q : Q)
    (hleft : left.head = none)
    (hcenter : center.head = some q)
    (hright : right.head = none) :
    (localStepCell δ left center right).head =
      if (δ q center.symbol).move = .stay
      then some (δ q center.symbol).nextState else none := by
  by_cases hmove : (δ q center.symbol).move = .stay
  · simp [localStepCell, incomingHead, firstHead, hleft, hcenter, hright, hmove]
  · simp [localStepCell, incomingHead, firstHead, hleft, hcenter, hright, hmove]

/-- With the sole source head on the right, the updated center receives its
state exactly when the source transition moves left. -/
theorem localStepCell_head_from_right_iff_direction
    {Q Γ : Type} (δ : TMTransition Q Γ)
    (left center right : TMCell Q Γ) (q : Q)
    (hleft : left.head = none)
    (hcenter : center.head = none)
    (hright : right.head = some q) :
    (localStepCell δ left center right).head =
      if (δ q right.symbol).move = .left
      then some (δ q right.symbol).nextState else none := by
  by_cases hmove : (δ q right.symbol).move = .left
  · simp [localStepCell, incomingHead, firstHead, hleft, hcenter, hright, hmove]
  · simp [localStepCell, incomingHead, firstHead, hleft, hcenter, hright, hmove]

end IMIA.PvsNP
