import Mathlib
import IMIA.Complexity.CNFDecoder

/-!
# W27.63: compositional CNF decoder round-trip lemmas

This module proves the append-preserving parser laws needed to establish
formula-level encode/decode round-trip. The theorem statements retain
the unconsumed suffix explicitly; this is essential for composing parsers.
Formula-level round-trip still requires CNF well-formedness because the
formula decoder deliberately rejects out-of-range variable indices.
-/

namespace IMIA.Complexity

/-- Unary decoding stops at its delimiter and preserves every following bit. -/
theorem decodeUnaryNatAux_encodeUnaryNat_append
    (count n : Nat) (suffix : List Bool) :
    decodeUnaryNatAux count (encodeUnaryNat n ++ suffix) =
      some (count + n, suffix) := by
  induction n generalizing count with
  | zero =>
      simp [encodeUnaryNat, decodeUnaryNatAux]
  | succ n ih =>
      change decodeUnaryNatAux (count + 1)
          (encodeUnaryNat n ++ suffix) =
        some (count + (n + 1), suffix)
      rw [ih]
      apply congrArg (fun k : Nat => some (k, suffix))
      calc
        count + 1 + n = count + (1 + n) := Nat.add_assoc count 1 n
        _ = count + (n + 1) := by rw [Nat.add_comm 1 n]

/-- Unary decoding preserves an arbitrary suffix. -/
theorem decodeUnaryNat_encodeUnaryNat_append
    (n : Nat) (suffix : List Bool) :
    decodeUnaryNat (encodeUnaryNat n ++ suffix) =
      some (n, suffix) := by
  simpa [decodeUnaryNat] using
    (decodeUnaryNatAux_encodeUnaryNat_append 0 n suffix)

/-- A literal parser consumes exactly one encoded literal. -/
theorem decodeCNFLiteral_encode_append
    (literal : CNFLiteral) (suffix : List Bool) :
    decodeCNFLiteral (encodeCNFLiteral literal ++ suffix) =
      some (literal, suffix) := by
  simp [decodeCNFLiteral, encodeCNFLiteral,
    decodeUnaryNat_encodeUnaryNat_append]

/-- A counted literal-list parser consumes exactly its canonical payload. -/
theorem decodeCNFLiterals_encode_append
    (literals : List CNFLiteral) (suffix : List Bool) :
    decodeCNFLiterals literals.length
      (literals.flatMap encodeCNFLiteral ++ suffix) =
        some (literals, suffix) := by
  induction literals with
  | nil =>
      rfl
  | cons literal rest ih =>
      change decodeCNFLiterals (rest.length + 1)
        (encodeCNFLiteral literal ++
          (List.flatten (List.map encodeCNFLiteral rest) ++ suffix)) =
        some (literal :: rest, suffix)
      rw [decodeCNFLiterals, decodeCNFLiteral_encode_append]
      simpa only [List.flatMap] using ih

/-- A clause parser consumes its count prefix and all encoded literals. -/
theorem decodeCNFClause_encode_append
    (clause : CNFClause) (suffix : List Bool) :
    decodeCNFClause (encodeCNFClause clause ++ suffix) =
      some (clause, suffix) := by
  simp [decodeCNFClause, encodeCNFClause,
    decodeUnaryNat_encodeUnaryNat_append,
    decodeCNFLiterals_encode_append]

end IMIA.Complexity
