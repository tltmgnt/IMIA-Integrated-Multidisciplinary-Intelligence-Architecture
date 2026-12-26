import Mathlib
import IMIA.Complexity.CNFClauseListRoundTrip

/-!
# W27.65: complete well-formed CNF formula encode/decode round trip

The theorem composes the two unary formula headers with the counted
clause-list parser. The well-formedness premise is essential because the
decoder rejects literals whose variable indices exceed the declared range.
-/

namespace IMIA.Complexity

/-- The complete canonical CNF serializer/parser round trip holds for
well-formed formulas. -/
theorem decodeCNFFormula_encodeCNFFormula
    (formula : CNFFormula)
    (hwell : CNFWellFormed formula) :
    decodeCNFFormula (encodeCNFFormula formula) = some formula := by
  unfold decodeCNFFormula encodeCNFFormula
  rw [List.append_assoc]
  simp only [decodeUnaryNat_encodeUnaryNat_append]
  have hrange :
      ∀ clause ∈ formula.clauses, ∀ literal ∈ clause,
        literal.variableIndex < formula.variableCount := by
    intro clause hclause literal hliteral
    exact hwell clause hclause literal hliteral
  have hclauses :=
    decodeCNFClauses_encode_append formula.variableCount
      formula.clauses [] hrange
  have hclauses' :
      decodeCNFClauses formula.variableCount formula.clauses.length
        (List.flatMap encodeCNFClause formula.clauses) =
          some (formula.clauses, []) := by
    simpa using hclauses
  rw [hclauses']
  rfl

end IMIA.Complexity
