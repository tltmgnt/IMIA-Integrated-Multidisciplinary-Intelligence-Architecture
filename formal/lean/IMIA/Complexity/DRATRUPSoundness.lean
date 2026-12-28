import IMIA.Complexity.DRATUnitPropagation

/-!
# DRAT RUP soundness

This module lifts unit-propagation soundness to a database-level RUP rule.
It proves that adding a clause whose negation leads to a unit-propagation
conflict preserves satisfiability. It does not formalize RAT, DRAT parsing,
or refinement of the Rust implementation.
-/

namespace IMIA.Complexity.DRAT

/-- An assignment satisfies a CNF database when it satisfies every clause. -/
def SatisfiesCNF (assignment : Nat → Bool)
    (database : List (List Literal)) : Prop :=
  ∀ clause, clause ∈ database → SatisfiesClause assignment clause

/-- Unit propagation whose every reason is an active clause in the database. -/
inductive DatabaseUnitPropagation (database : List (List Literal)) :
    List Literal → List Literal → Prop
  | refl (assumptions : List Literal) :
      DatabaseUnitPropagation database assumptions assumptions
  | add {assumptions clause unit} :
      clause ∈ database →
      UnitStep assumptions clause unit →
      DatabaseUnitPropagation database assumptions (assumptions ++ [unit])
  | trans {initial middle final} :
      DatabaseUnitPropagation database initial middle →
      DatabaseUnitPropagation database middle final →
      DatabaseUnitPropagation database initial final

/-- Every database model extending the initial assumptions extends the
state reached by database-justified unit propagation. -/
theorem databaseUnitPropagation_sound
    {database : List (List Literal)} {initial final : List Literal}
    (hprop : DatabaseUnitPropagation database initial final)
    (assignment : Nat → Bool)
    (hext : Extends assignment initial)
    (hdb : SatisfiesCNF assignment database) :
    Extends assignment final := by
  induction hprop with
  | refl assumptions =>
      exact hext
  | @add assumptions clause unit hreason hunit =>
      intro literal hliteral
      have hmem : literal ∈ assumptions ∨ literal ∈ [unit] :=
        List.mem_append.mp hliteral
      rcases hmem with hprior | hnew
      · exact hext literal hprior
      · have hunit_eq : literal = unit := by
          simpa using hnew
        subst literal
        exact unitClause_forces_literal assignment assumptions clause unit
          hext hunit (hdb clause hreason)
  | trans hfirst hsecond ihfirst ihsecond =>
      exact ihsecond (ihfirst hext)

/-- A clause is RUP when assuming the negation of each of its literals
allows database-justified unit propagation to reach a conflict. -/
def RUP (database : List (List Literal)) (clause : List Literal) : Prop :=
  ∃ final,
    DatabaseUnitPropagation database (clause.map Literal.negate) final ∧
    HasConflict final

/-- Every model of the active database satisfies every RUP clause. -/
theorem rup_clause_satisfied
    {database : List (List Literal)} {clause : List Literal}
    (hrup : RUP database clause)
    (assignment : Nat → Bool)
    (hdb : SatisfiesCNF assignment database) :
    SatisfiesClause assignment clause := by
  by_contra hnot
  rcases hrup with ⟨final, hprop, hconflict⟩
  have hnegated : Extends assignment (clause.map Literal.negate) := by
    intro literal hliteral
    rcases List.mem_map.mp hliteral with ⟨original, horiginal, hEq⟩
    have hfalse : evalLiteral assignment original = false := by
      by_contra hne
      have htrue : evalLiteral assignment original = true := by
        cases hvalue : evalLiteral assignment original <;> simp_all
      exact hnot ⟨original, horiginal, htrue⟩
    rw [← hEq, eval_negate, hfalse]
    rfl
  have hfinal := databaseUnitPropagation_sound hprop assignment hnegated hdb
  exact conflict_excludes_assignment assignment final hconflict hfinal

/-- Adding a RUP clause preserves satisfiability of a finite CNF database. -/
theorem rup_addition_preserves_satisfiability
    {database : List (List Literal)} {clause : List Literal}
    (hrup : RUP database clause) :
    (∃ assignment, SatisfiesCNF assignment database) ↔
      (∃ assignment, SatisfiesCNF assignment (database ++ [clause])) := by
  constructor
  · rintro ⟨assignment, hdb⟩
    refine ⟨assignment, ?_⟩
    intro current hmem
    have hsplit : current ∈ database ∨ current ∈ [clause] :=
      List.mem_append.mp hmem
    rcases hsplit with hprior | hnew
    · exact hdb current hprior
    · have hcurrent : current = clause := by
        simpa using hnew
      subst current
      exact rup_clause_satisfied hrup assignment hdb
  · rintro ⟨assignment, hdb⟩
    refine ⟨assignment, ?_⟩
    intro current hcurrent
    exact hdb current (List.mem_append.mpr (Or.inl hcurrent))

end IMIA.Complexity.DRAT
