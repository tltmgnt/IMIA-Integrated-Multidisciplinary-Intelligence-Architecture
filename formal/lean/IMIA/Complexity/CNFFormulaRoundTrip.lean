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
  rw [← List.append_assoc]
  rw [decodeUnaryNat_encodeUnaryNat_append]
  rw [decodeUnaryNat_encodeUnaryNat_append]
  have hclauses :
      decodeCNFClauses formula.variableCount formula.clauses.length
        (formula.clauses.flatMap encodeCNFClause) =
          some (formula.clauses, []) := by
    apply decodeCNFClauses_encode_append
    intro clause hclause literal hliteral
    exact hwell clause hclause literal hliteral
  rw [hclauses]

end IMIA.Complexity
