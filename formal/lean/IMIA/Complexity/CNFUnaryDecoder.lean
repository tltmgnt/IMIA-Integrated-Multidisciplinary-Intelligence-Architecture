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
      simp only [encodeUnaryNat, List.replicate_succ, List.append_assoc,
        decodeUnaryNatAux]
      simpa [Nat.add_assoc] using ih (count + 1)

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
  have hpairs : (n, ([] : List Bool)) = (m, ([] : List Bool)) := by
    rw [← decodeUnaryNat_encodeUnaryNat n, ← decodeUnaryNat_encodeUnaryNat m]
    exact hdecode
  exact congrArg Prod.fst hpairs

/-- Auxiliary characterization of successful scans, including the
number of true bits already consumed before the current suffix. -/
theorem decodeUnaryNatAux_preserves_suffix
    (count : Nat) (bits : List Bool) (n : Nat) (rest : List Bool)
    (h : decodeUnaryNatAux count bits = some (n, rest)) :
    ∃ k, n = count + k ∧ bits = List.replicate k true ++ false :: rest := by
  induction bits generalizing count n rest with
  | nil =>
      simp [decodeUnaryNatAux] at h
  | cons bit tail ih =>
      cases bit with
      | false =>
          simp only [decodeUnaryNatAux, Option.some.injEq, Prod.mk.injEq] at h
          rcases h with ⟨rfl, rfl⟩
          exact ⟨0, by simp, by simp [List.replicate]⟩
      | true =>
          simp only [decodeUnaryNatAux] at h
          obtain ⟨k, hk, hbits⟩ := ih (count + 1) n rest h
          refine ⟨k + 1, ?_, ?_⟩
          · omega
          · simp [List.replicate_succ, hbits, List.append_assoc]

/-- A successful parse preserves the exact unconsumed suffix. -/
theorem decodeUnaryNat_preserves_suffix
    (bits : List Bool) (n : Nat) (rest : List Bool)
    (h : decodeUnaryNat bits = some (n, rest)) :
    bits = List.replicate n true ++ false :: rest := by
  obtain ⟨k, hk, hbits⟩ :=
    decodeUnaryNatAux_preserves_suffix 0 bits n rest (by
      simpa [decodeUnaryNat] using h)
  have : k = n := by omega
  simpa [this] using hbits

end IMIA.Complexity
