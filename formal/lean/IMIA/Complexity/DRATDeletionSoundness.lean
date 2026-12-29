import IMIA.Complexity.DRATRUPSoundness

/-!
# R25 formal boundary: deletion preserves satisfiability

This file formalizes the model-level effect of deleting one occurrence of an
active clause from a finite clause database. It is deliberately separate from
the byte parser and from the executable Rust/C++ checkers.

The theorem is one direction: every model of the pre-deletion database remains
a model after deletion. It does not claim that a model of the reduced database
satisfies the original database, and it does not formalize RUP/RAT additions.
-/

namespace IMIA.Complexity.DRAT

/-- Remove the first occurrence of a clause, preserving later duplicates. -/
def deleteFirstClause (target : List Literal) :
    List (List Literal) → List (List Literal)
  | [] => []
  | clause :: rest =>
      if clause = target then rest else clause :: deleteFirstClause target rest

/-- Every clause retained after deleting one occurrence was in the original
database. Duplicate occurrences are not collapsed by this operation. -/
theorem deleteFirstClause_mem
    (target candidate : List Literal) (database : List (List Literal))
    (hmem : candidate ∈ deleteFirstClause target database) :
    candidate ∈ database := by
  induction database with
  | nil =>
      simp [deleteFirstClause] at hmem
  | cons head tail ih =>
      by_cases h : head = target
      · have htail : candidate ∈ tail := by
          simpa [deleteFirstClause, h] using hmem
        exact List.mem_cons_of_mem head htail
      · have hmem' : candidate = head ∨ candidate ∈ deleteFirstClause target tail := by
          simpa [deleteFirstClause, h] using hmem
        rcases hmem' with hhead | htail
        · exact List.mem_cons.mpr (Or.inl hhead)
        · exact List.mem_cons_of_mem head (ih htail)

/-- Deleting one active clause cannot destroy satisfiability: the same
assignment satisfies every clause remaining in the database. -/
theorem deleteFirstClause_preserves_satisfiability
    (target : List Literal) (database : List (List Literal)) :
    (∃ assignment, SatisfiesCNF assignment database) →
    (∃ assignment, SatisfiesCNF assignment (deleteFirstClause target database)) := by
  rintro ⟨assignment, hdatabase⟩
  refine ⟨assignment, ?_⟩
  intro clause hclause
  exact hdatabase clause (deleteFirstClause_mem target clause database hclause)

end IMIA.Complexity.DRAT
