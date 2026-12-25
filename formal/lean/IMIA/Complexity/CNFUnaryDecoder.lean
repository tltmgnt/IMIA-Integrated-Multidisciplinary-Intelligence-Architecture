import Mathlib
import IMIA.Complexity.CNFSerialization

/-!
# W27.56: total unary-prefix decoder

The decoder consumes through the first false delimiter and returns both
the decoded natural number and the unconsumed suffix. Inputs without a
delimiter are rejected. This establishes a total parser for the primitive
length prefix; it does not yet parse literals, clauses, or formulas.
-/

namespace IMIA.Complexity

/-- Decode a unary natural while carrying the number of true bits read.
The result preserves the suffix after the first false delimiter. -/
def decodeUnaryNatAux : Nat → List Bool → Option (Nat × List Bool)
  | _, [] => none
  | count, false :: rest => some (count, rest)
  | count, true :: rest => decodeUnaryNatAux (count + 1) rest

/-- Decode a unary natural from the start of a bitstring. -/
def decodeUnaryNat (bits : List Bool) : Option (Nat × List Bool) :=
  decodeUnaryNatAux 0 bits

/-- The decoder rejects a bitstring that ends before a delimiter. -/
theorem decodeUnaryNatAux_rejects_empty (count : Nat) :
    decodeUnaryNatAux count [] = none := by
  rfl

/-- Decoding a canonical unary numeral returns its value and an empty suffix. -/
theorem decodeUnaryNatAux_encodeUnaryNat (count n : Nat) :
    decodeUnaryNatAux count (encodeUnaryNat n) =
      some (count + n, []) := by
  induction n generalizing count with
  | zero =>
      simp [encodeUnaryNat, decodeUnaryNatAux]
  | succ n ih =>
      simp [encodeUnaryNat, decodeUnaryNatAux, ih, Nat.add_assoc]

/-- Canonical unary encodings round-trip through the total decoder. -/
theorem decodeUnaryNat_encodeUnaryNat (n : Nat) :
    decodeUnaryNat (encodeUnaryNat n) = some (n, []) := by
  simpa [decodeUnaryNat] using
    (decodeUnaryNatAux_encodeUnaryNat 0 n)

/-- Canonical unary encoding is injective. -/
theorem encodeUnaryNat_injective :
    Function.Injective encodeUnaryNat := by
  intro n m h
  have hdecode := congrArg decodeUnaryNat h
  have hpairs : (n, []) = (m, []) := by
    simpa [decodeUnaryNat_encodeUnaryNat] using hdecode
  exact congrArg Prod.fst hpairs

/-- A successful parse preserves the exact unconsumed suffix. -/
theorem decodeUnaryNat_preserves_suffix
    (bits : List Bool) (n : Nat) (rest : List Bool)
    (h : decodeUnaryNat bits = some (n, rest)) :
    bits = List.replicate n true ++ false :: rest := by
  unfold decodeUnaryNat at h
  generalize 0 = count at h ⊢
  induction bits generalizing count n rest with
  | nil =>
      simp [decodeUnaryNatAux] at h
  | cons bit tail ih =>
      cases bit with
      | false =>
          simp [decodeUnaryNatAux] at h
          rcases h with ⟨rfl, rfl⟩
          simp [List.replicate]
      | true =>
          simp only [decodeUnaryNatAux] at h
          have htail := ih (count + 1) n rest h
          simp [List.replicate_succ, htail, Nat.add_comm,
            Nat.add_left_comm, Nat.add_assoc]

end IMIA.Complexity
