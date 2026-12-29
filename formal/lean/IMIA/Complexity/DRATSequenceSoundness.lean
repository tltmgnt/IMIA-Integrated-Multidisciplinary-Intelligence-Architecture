import IMIA.Complexity.DRATRUPSoundness
import IMIA.Complexity.DRATRATSoundness
import IMIA.Complexity.DRATDeletionSoundness

/-!
# R25 finite-sequence satisfiability preservation

This module composes the repository's abstract RUP-addition, RAT-addition,
and single-occurrence deletion preservation theorems over a finite sequence
of database states.

The sequence relation is intentionally an abstract semantic model. It does
not parse DRAT bytes, establish correspondence with an external DRAT format,
or prove refinement of the Rust/C++ checkers.
-/

namespace IMIA.Complexity.DRAT

/-- One permitted abstract database transition. -/
inductive DRATStep : List (List Literal) → List (List Literal) → Prop
  | rup {database : List (List Literal)} {clause : List Literal}
      (hrup : RUP database clause) :
      DRATStep database (database ++ [clause])
  | rat {database : List (List Literal)} {clause : List Literal}
      {pivot : Literal} (hrat : RAT database clause pivot) :
      DRATStep database (database ++ [clause])
  | deletion {database : List (List Literal)} {target : List Literal}
      (_hmem : target ∈ database) :
      DRATStep database (deleteFirstClause target database)

/-- A finite sequence of abstract RUP, RAT, and deletion transitions. -/
inductive DRATSequence :
    List (List Literal) → List (List Literal) → Prop
  | refl (database : List (List Literal)) :
      DRATSequence database database
  | step {initial middle final : List (List Literal)}
      (hstep : DRATStep initial middle)
      (hrest : DRATSequence middle final) :
      DRATSequence initial final

/-- Each abstract DRAT step preserves existence of a satisfying assignment. -/
theorem dratStep_preserves_satisfiability
    {initial final : List (List Literal)}
    (hstep : DRATStep initial final) :
    (∃ assignment, SatisfiesCNF assignment initial) →
      (∃ assignment, SatisfiesCNF assignment final) := by
  cases hstep with
  | rup hrup =>
      exact (rup_addition_preserves_satisfiability hrup).mp
  | rat hrat =>
      exact rat_addition_preserves_satisfiability hrat
  | deletion hmem =>
      exact deleteFirstClause_preserves_satisfiability _ _

/-- Satisfiability is preserved across every finite abstract DRAT sequence. -/
theorem dratSequence_preserves_satisfiability
    {initial final : List (List Literal)}
    (hsequence : DRATSequence initial final) :
    (∃ assignment, SatisfiesCNF assignment initial) →
      (∃ assignment, SatisfiesCNF assignment final) := by
  induction hsequence with
  | refl database =>
      exact id
  | @step initial middle final hstep hrest ih =>
      intro hsat
      exact ih (dratStep_preserves_satisfiability hstep hsat)

/-- Axiom audit target: finite-sequence preservation. -/
#print axioms dratSequence_preserves_satisfiability

end IMIA.Complexity.DRAT
