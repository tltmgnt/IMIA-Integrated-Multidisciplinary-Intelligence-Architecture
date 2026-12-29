import IMIA.Complexity.DRATRATSoundness

/-!
# DRAT RAT semantic edge-case fixtures

Small kernel-checked fixtures for the structural edge cases around RAT
resolvents and pivot assignment. These fixtures exercise list semantics and
both pivot polarities. They do not replace a full DRAT trace checker,
independent solver comparison, or a proof of Rust-to-Lean refinement.
-/

namespace IMIA.Complexity.DRAT.AdversarialFixtures

private def p : Literal := ⟨0, true⟩
private def notP : Literal := Literal.negate p
private def q : Literal := ⟨1, true⟩
private def r : Literal := ⟨2, false⟩

/-- Repeated pivot occurrences are all removed from the left clause. -/
theorem duplicate_left_pivots_removed :
    removeLiteral p [p, q, p, q] = [q, q] := by
  decide

/-- Repeated complementary-pivot occurrences are all removed on the right. -/
theorem duplicate_right_pivots_removed :
    removeLiteral notP [notP, r, notP] = [r] := by
  decide

/-- An empty resolvent remains empty; no witness is fabricated. -/
theorem empty_resolvent_stays_empty :
    ratResolvent p [p] [notP] = [] := by
  decide

/-- Duplicates not equal to the removed pivot are preserved by this
specification; normalization is not silently assumed. -/
theorem nonpivot_duplicates_preserved :
    ratResolvent p [p, q, q] [notP, r, r] = [q, q, r, r] := by
  decide

/-- The same structural behavior holds when the pivot is negative. -/
theorem negative_pivot_resolvent :
    ratResolvent notP [notP, q, notP] [p, r, p] = [q, r] := by
  decide

/-- Pivot reassignment satisfies a positive pivot. -/
theorem positive_pivot_flip :
    evalLiteral (setPivotAssignment (fun _ => false) p) p = true := by
  exact eval_setPivotAssignment_pivot (fun _ => false) p

/-- Pivot reassignment also satisfies a negative pivot. -/
theorem negative_pivot_flip :
    evalLiteral (setPivotAssignment (fun _ => true) notP) notP = true := by
  exact eval_setPivotAssignment_pivot (fun _ => true) notP

/-- A non-pivot variable is unchanged by either polarity of the pivot. -/
theorem nonpivot_value_unchanged :
    evalLiteral (setPivotAssignment (fun _ => false) p) q =
      evalLiteral (fun _ => false) q := by
  apply eval_setPivotAssignment_of_ne
  decide

end IMIA.Complexity.DRAT.AdversarialFixtures
