import Mathlib
import IMIA.Complexity.CNFDecoder

/-!
# Gate B1: serialized input-size bounds for successful CNF decoding

The canonical encoding begins with a unary variable-count header. This
module isolates the elementary size fact needed by the SAT certificate
argument: a successful decoder cannot recover a variable count larger
than the bitstring that contains its header.
-/

namespace IMIA.Complexity

/-- A successful unary decode cannot count more true bits than the
number of bits consumed, even when decoding starts with an offset. -/
theorem decodeUnaryNatAux_value_le_count_add_length
    (count value : Nat) (bits suffix : List Bool)
    (hdecode : decodeUnaryNatAux count bits = some (value, suffix)) :
    value ≤ count + bits.length := by
  induction bits generalizing count value suffix with
  | nil =>
      simp [decodeUnaryNatAux] at hdecode
  | cons bit rest ih =>
      cases bit with
      | false =>
          simp [decodeUnaryNatAux] at hdecode
          cases hdecode
          omega
      | true =>
          simp only [decodeUnaryNatAux] at hdecode
          have h := ih (count + 1) value suffix hdecode
          simp only [List.length_cons]
          omega

/-- The value decoded from a unary header is bounded by the complete
bitstring length. -/
theorem decodeUnaryNat_value_le_length
    (bits : List Bool) (value : Nat) (suffix : List Bool)
    (hdecode : decodeUnaryNat bits = some (value, suffix)) :
    value ≤ bits.length := by
  have h := decodeUnaryNatAux_value_le_count_add_length
    0 value bits suffix (by simpa [decodeUnaryNat] using hdecode)
  simpa using h

/-- Every successfully decoded CNF formula has no more declared
variables than input bits. This follows solely from its first unary
header; no assumption about satisfiability or well-formed assignments
is used. -/
theorem decodeCNFFormula_success_variableCount_le_input_length
    (bits : List Bool) (formula : CNFFormula)
    (hdecode : decodeCNFFormula bits = some formula) :
    formula.variableCount ≤ bits.length := by
  unfold decodeCNFFormula at hdecode
  cases hvariables : decodeUnaryNat bits with
  | none =>
      simp [hvariables] at hdecode
  | some header =>
      rcases header with ⟨variableCount, afterVariables⟩
      simp only [hvariables] at hdecode
      have hbound := decodeUnaryNat_value_le_length
        bits variableCount afterVariables hvariables
      cases hclauses : decodeUnaryNat afterVariables with
      | none =>
          simp [hclauses] at hdecode
      | some clauseHeader =>
          rcases clauseHeader with ⟨clauseCount, payload⟩
          simp only [hclauses] at hdecode
          cases hparsed : decodeCNFClauses variableCount clauseCount payload with
          | none =>
              simp [hparsed] at hdecode
          | some parsed =>
              rcases parsed with ⟨clauses, trailing⟩
              cases trailing with
              | nil =>
                  simp only [hparsed] at hdecode
                  cases hdecode
                  exact hbound
              | cons bit rest =>
                  simp [hparsed] at hdecode

end IMIA.Complexity
