import IMIA.Complexity.DRATRUPSoundness

/-!
# DRAT RAT specification and pivot-assignment foundations

This module defines the clause resolvents used by the RAT rule and proves
basic facts about changing an assignment at the pivot variable. It also
connects the RAT resolvent obligations to the already formalized RUP
entailment theorem.

The full RAT satisfiability-preservation theorem and the DRAT sequence
refinement are intentionally not claimed here.
-/

namespace IMIA.Complexity.DRAT

/-- Change an assignment only at the variable selected by the RAT pivot,
setting that variable to the polarity required to satisfy the pivot. -/
def setPivotAssignment (assignment : Nat → Bool) (pivot : Literal) :
    Nat → Bool :=
  fun variable => if variable = pivot.varId then pivot.positive
    else assignment variable

/-- The pivot is true under the assignment modified at its variable. -/
theorem eval_setPivotAssignment_pivot
    (assignment : Nat → Bool) (pivot : Literal) :
    evalLiteral (setPivotAssignment assignment pivot) pivot = true := by
  cases h : pivot.positive <;>
    simp [evalLiteral, setPivotAssignment, h]

/-- Literals on variables other than the pivot variable retain their value. -/
theorem eval_setPivotAssignment_of_ne
    (assignment : Nat → Bool) (pivot literal : Literal)
    (hne : literal.varId ≠ pivot.varId) :
    evalLiteral (setPivotAssignment assignment pivot) literal =
      evalLiteral assignment literal := by
  simp [evalLiteral, setPivotAssignment, hne]

/-- The complement of the pivot is false after changing the pivot variable. -/
theorem eval_setPivotAssignment_negate
    (assignment : Nat → Bool) (pivot : Literal) :
    evalLiteral (setPivotAssignment assignment pivot)
      (Literal.negate pivot) = false := by
  rw [eval_negate]
  rw [eval_setPivotAssignment_pivot]
  rfl

/-- Remove every occurrence of a literal from a clause. -/
def removeLiteral (literal : Literal) (clause : List Literal) : List Literal :=
  clause.filter (fun candidate => candidate != literal)

/-- The resolvent of clauses C and D on pivot p. -/
def ratResolvent (pivot : Literal) (left right : List Literal) :
    List Literal :=
  removeLiteral pivot left ++
    removeLiteral (Literal.negate pivot) right

/-- A clause has the RAT property on pivot p when p occurs in the clause
and every active clause containing the complementary pivot has a RUP
resolvent with it. -/
def RAT (database : List (List Literal)) (clause : List Literal)
    (pivot : Literal) : Prop :=
  pivot ∈ clause ∧
    ∀ otherClause, otherClause ∈ database →
      Literal.negate pivot ∈ otherClause →
      RUP database (ratResolvent pivot clause otherClause)

/-- Every RAT resolvent is entailed by the active database. -/
theorem rat_resolvents_satisfied
    {database : List (List Literal)} {clause : List Literal}
    {pivot : Literal}
    (hrat : RAT database clause pivot)
    (assignment : Nat → Bool)
    (hdb : SatisfiesCNF assignment database)
    (otherClause : List Literal)
    (hother : otherClause ∈ database)
    (hcomplement : Literal.negate pivot ∈ otherClause) :
    SatisfiesClause assignment (ratResolvent pivot clause otherClause) := by
  exact rup_clause_satisfied
    (hrat.2 otherClause hother hcomplement) assignment hdb

end IMIA.Complexity.DRAT
