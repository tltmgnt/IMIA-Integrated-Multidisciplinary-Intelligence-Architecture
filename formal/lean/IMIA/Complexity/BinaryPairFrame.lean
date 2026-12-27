import Mathlib
import IMIA.Complexity.BinaryCertificate

/-!
# W27.70 — Gate B3b.2: unary pair-frame parser

This module formalizes the first framing stage of the SAT_bin TM2 plan.
It recognizes the unary word-length prefix and proves that the canonical
`encodeBinaryPair` representation is parsed with the intended boundary.

This is a pure semantic parser lemma. It is not yet a TM2 implementation,
a machine simulation theorem, or a polynomial-time witness.
-/

namespace IMIA.Complexity

/-- Parse a unary natural-number prefix terminated by false.
The returned suffix begins immediately after the delimiter. -/
def parseUnaryPrefix : List Bool → Option (ℕ × List Bool)
  | [] => none
  | false :: suffix => some (0, suffix)
  | true :: suffix =>
      match parseUnaryPrefix suffix with
      | none => none
      | some (n, rest) => some (n + 1, rest)

/-- A unary prefix followed by its delimiter parses to its count and suffix. -/
theorem parseUnaryPrefix_replicate (n : ℕ) (suffix : List Bool) :
    parseUnaryPrefix (List.replicate n true ++ false :: suffix) =
      some (n, suffix) := by
  induction n with
  | zero => rfl
  | succ n ih =>
      simpa [List.replicate_succ, parseUnaryPrefix, ih]

/-- Parse and validate the unary word-length frame. The suffix must contain
at least the declared number of word bits; any remaining bits are the
certificate. This stage intentionally returns the boundary rather than
copying or evaluating either payload. -/
def parseBinaryPairPrefix (bits : List Bool) :
    Option (ℕ × List Bool) :=
  match parseUnaryPrefix bits with
  | none => none
  | some (wordLength, suffix) =>
      if wordLength ≤ suffix.length then
        some (wordLength, suffix)
      else
        none

/-- The canonical encoded pair has exactly the expected unary boundary:
the declared word length is the original word length and the remaining
suffix is the word followed by the certificate. -/
theorem parseBinaryPairPrefix_encode (word certificate : List Bool) :
    parseBinaryPairPrefix (encodeBinaryPair word certificate) =
      some (word.length, word ++ certificate) := by
  unfold parseBinaryPairPrefix encodeBinaryPair
  rw [parseUnaryPrefix_replicate]
  have hlen : word.length ≤ (word ++ certificate).length := by
    simp
  simp [hlen]

/-- The frame parser never accepts a delimiter whose declared word length
exceeds the available suffix length. -/
theorem parseBinaryPairPrefix_length_valid
    (bits : List Bool) (n : ℕ) (suffix : List Bool)
    (h : parseBinaryPairPrefix bits = some (n, suffix)) :
    n ≤ suffix.length := by
  unfold parseBinaryPairPrefix at h
  split at h
  · contradiction
  · rename_i parsed hparsed
    cases parsed with
    | mk parsedLength parsedSuffix =>
        simp only [Option.some.injEq, Prod.mk.injEq] at h
        subst n
        subst suffix
        split at h
        · assumption
        · contradiction

end IMIA.Complexity
