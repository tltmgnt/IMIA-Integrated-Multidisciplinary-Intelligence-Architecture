import Mathlib
import IMIA.Complexity.CNFSerialization

/-!
# W27.56: total unary-prefix decoder

The decoder consumes through the first false delimiter and returns both
the decoded natural number and the unconsumed suffix. Inputs without a
delimiter are rejected. This is the primitive parser used by later CNF
literal, clause, and formula parsers.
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
      change decodeUnaryNatAux (count + 1)
          (encodeUnaryNat n) =
        some (count + (n + 1), [])
      rw [ih]
      apply congrArg (fun k : Nat => some (k, []))
      calc
        count + 1 + n = count + (1 + n) := Nat.add_assoc count 1 n
        _ = count + (n + 1) := by rw [Nat.add_comm 1 n]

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
  rw [decodeUnaryNat_encodeUnaryNat n,
    decodeUnaryNat_encodeUnaryNat m] at hdecode
  exact congrArg Prod.fst (Option.some.inj hdecode)

end IMIA.Complexity
