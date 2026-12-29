import IMIA.Complexity.DRATRUPSoundness

/-!
# DRAT RAT specification and pivot-assignment foundations

This module defines the clause resolvents used by the RAT rule and proves
basic facts about changing an assignment at the pivot variable. It also
connects the RAT resolvent obligations to the already formalized RUP
entailment theorem.

The one-step RAT satisfiability-preservation theorem is proved below.
A full DRAT sequence refinement is not claimed here.
-/

namespace IMIA.Complexity.DRAT

/-- Change an assignment only at the variable selected by the RAT pivot,
setting that variable to the polarity required to satisfy the pivot. -/
def setPivotAssignment (assignment : Nat → Bool) (pivot : Literal) :
    Nat → Bool :=
  fun v => if v = pivot.varId then pivot.positive else assignment v

/-- The pivot is true under the assignment modified at its variable. -/
theorem eval_setPivotAssignment_pivot
    (assignment : Nat → Bool) (pivot : Literal) :
    evalLiteral (setPivotAssignment assignment pivot) pivot = true := by
  simp [evalLiteral, setPivotAssignment]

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

/-- If two literals have the same variable, they are either equal or
complements. -/
theorem same_var_literal_eq_or_negate
    (literal pivot : Literal) (hvar : literal.varId = pivot.varId) :
    literal = pivot ∨ literal = Literal.negate pivot := by
  cases literal with
  | mk literalVar literalPositive =>
    cases pivot with
    | mk pivotVar pivotPositive =>
      have hv : literalVar = pivotVar := hvar
      subst pivotVar
      cases literalPositive <;> cases pivotPositive <;>
        simp [Literal.negate]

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


/-- A RAT addition preserves satisfiability of the active database.

The proof follows the pivot-flip argument: if the candidate is already true,
keep the original model. Otherwise flip only the pivot variable. Every
opposing clause is then satisfied by a non-pivot literal in its RUP
resolvent; every non-opposing clause retains an original non-pivot witness.
-/
theorem rat_addition_preserves_satisfiability
    {database : List (List Literal)} {clause : List Literal}
    {pivot : Literal} (hrat : RAT database clause pivot) :
    (∃ assignment, SatisfiesCNF assignment database) →
      (∃ assignment, SatisfiesCNF assignment (database ++ [clause])) := by
  rintro ⟨assignment, hdb⟩
  by_cases hcand : SatisfiesClause assignment clause
  · refine ⟨assignment, ?_⟩
    intro current hcurrent
    rcases List.mem_append.mp hcurrent with hprior | hnew
    · exact hdb current hprior
    · have hEq : current = clause := by simpa using hnew
      subst current
      exact hcand
  · let changed := setPivotAssignment assignment pivot
    have hpivot : evalLiteral assignment pivot = false := by
      by_contra hnot
      have htrue : evalLiteral assignment pivot = true := by
        cases hval : evalLiteral assignment pivot <;> simp_all
      exact hcand ⟨pivot, hrat.1, htrue⟩
    have hclause_false : ∀ literal, literal ∈ clause →
        evalLiteral assignment literal = false := by
      intro literal hmem
      by_contra hnot
      have htrue : evalLiteral assignment literal = true := by
        cases hval : evalLiteral assignment literal <;> simp_all
      exact hcand ⟨literal, hmem, htrue⟩
    have hchanged_db : SatisfiesCNF changed database := by
      intro otherClause hother
      by_cases hcomplement : Literal.negate pivot ∈ otherClause
      · have hres := rat_resolvents_satisfied hrat assignment hdb
          otherClause hother hcomplement
        obtain ⟨witness, hwitness, hwitness_true⟩ := hres
        have hwitness_right :
            witness ∈ removeLiteral (Literal.negate pivot) otherClause := by
          rcases List.mem_append.mp hwitness with hleft | hright
          · have hleftmem : witness ∈ clause :=
              (List.mem_filter.mp hleft).1
            exact False.elim (by
              rw [hclause_false witness hleftmem] at hwitness_true
              cases hwitness_true)
          · exact hright
        have hfiltered :
            witness ∈ List.filter
              (fun candidate => candidate != Literal.negate pivot) otherClause := by
          simpa [removeLiteral] using hwitness_right
        have hfilter_parts := List.mem_filter.mp hfiltered
        have hother_mem : witness ∈ otherClause := hfilter_parts.1
        have hnot_neg : witness ≠ Literal.negate pivot := by
          simpa using hfilter_parts.2
        have hvar_ne : witness.varId ≠ pivot.varId := by
          intro heq
          rcases same_var_literal_eq_or_negate witness pivot heq with heq | heq
          · subst witness
            simp [hpivot] at hwitness_true
          · exact hnot_neg heq
        refine ⟨witness, hother_mem, ?_⟩
        rw [eval_setPivotAssignment_of_ne assignment pivot witness hvar_ne]
        exact hwitness_true
      · obtain ⟨witness, hwitness, hwitness_true⟩ := hdb otherClause hother
        have hvar_ne : witness.varId ≠ pivot.varId := by
          intro heq
          rcases same_var_literal_eq_or_negate witness pivot heq with heq | heq
          · subst witness
            rw [hpivot] at hwitness_true
            cases hwitness_true
          · subst witness
            exact hcomplement hwitness
        refine ⟨witness, hwitness, ?_⟩
        rw [eval_setPivotAssignment_of_ne assignment pivot witness hvar_ne]
        exact hwitness_true
    refine ⟨changed, ?_⟩
    intro current hcurrent
    rcases List.mem_append.mp hcurrent with hprior | hnew
    · exact hchanged_db current hprior
    · have hEq : current = clause := by simpa using hnew
      subst current
      obtain ⟨pivotInClause, _⟩ := hrat
      exact ⟨pivot, pivotInClause, eval_setPivotAssignment_pivot assignment pivot⟩

end IMIA.Complexity.DRAT
