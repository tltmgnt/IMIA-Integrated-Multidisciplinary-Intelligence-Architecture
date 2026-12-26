import Mathlib
import IMIA.Complexity.CNFDecoderRoundTrip

/-!
# W27.64: counted CNF clause-list decoder round trip

This module composes the already-proved clause parser across a formula's
clause list. The range-check premise is exactly the CNF well-formedness
condition; no out-of-range literal is silently accepted.
-/

namespace IMIA.Complexity

/-- A well-formed clause passes the decoder's executable variable-range
check. -/
theorem cnfClause_all_indices_lt
    (clause : CNFClause) (variableCount : Nat)
    (hwell : ∀ literal ∈ clause,
      literal.variableIndex < variableCount) :
    clause.all (fun literal =>
      decide (literal.variableIndex < variableCount)) = true := by
  apply List.all_eq_true.mpr
  intro literal hmem
  apply of_decide_eq_true
  exact decide_eq_true_eq.mpr (hwell literal hmem)

/-- The counted clause-list decoder consumes precisely the canonical
encoding of every clause and preserves an arbitrary suffix, provided
all literal indices are within the declared variable range. -/
theorem decodeCNFClauses_encode_append
    (variableCount : Nat) (clauses : List CNFClause)
    (suffix : List Bool)
    (hwell : ∀ clause ∈ clauses, ∀ literal ∈ clause,
      literal.variableIndex < variableCount) :
    decodeCNFClauses variableCount clauses.length
      (clauses.flatMap encodeCNFClause ++ suffix) =
        some (clauses, suffix) := by
  induction clauses with
  | nil =>
      rfl
  | cons clause rest ih =>
      simp only [List.length_cons, List.flatMap_cons]
      rw [decodeCNFClauses]
      rw [List.append_assoc]
      rw [decodeCNFClause_encode_append]
      have hClause : clause.all (fun literal =>
          decide (literal.variableIndex < variableCount)) = true :=
        cnfClause_all_indices_lt clause variableCount
          (fun literal hmem => hwell clause (by simp) literal hmem)
      simp only [hClause, ↓reduceIte]
      have hRest : ∀ item ∈ rest, ∀ literal ∈ item,
          literal.variableIndex < variableCount := by
        intro item hitem literal hliteral
        exact hwell item (by simp [hitem]) literal hliteral
      rw [ih hRest]

end IMIA.Complexity
