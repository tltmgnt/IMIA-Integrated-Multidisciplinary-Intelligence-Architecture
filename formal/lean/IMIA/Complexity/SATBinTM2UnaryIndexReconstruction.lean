import Mathlib
import IMIA.Complexity.CNFDecoderRoundTrip
import IMIA.Complexity.SATBinTM2StackOrientation

/-!
# W27.84 — Gate B3b.12: decode unary literal indices from retained stacks

A literal record is a unary variable index followed by one polarity bit.
The scanner's physical stack is reverse-stream ordered, so reconstruction
first reverses that stack and then applies the canonical literal decoder.
These lemmas establish exact unary-index and polarity recovery, including
preservation of a following suffix.

This is a decoder correspondence theorem over a retained stack value. It
does not yet establish that a complete scanner execution places the correct
record on that stack or that the TM2 machine performs this decoder.
-/

namespace IMIA.Complexity

/-- Decode one literal from its physical retained stack. The stack is
reverse-stream ordered because scanner pushes prepend. -/
def decodeSATBinRetainedLiteralStack (physicalStack : List Bool) :
    Option (CNFLiteral × List Bool) :=
  decodeCNFLiteral physicalStack.reverse

/-- A canonical literal pushed onto an initially empty stack is recovered
with its exact variable index, polarity, and following stream suffix. -/
theorem decodeSATBinRetainedLiteralStack_encode_append
    (literal : CNFLiteral) (suffix : List Bool) :
    decodeSATBinRetainedLiteralStack
      ((encodeCNFLiteral literal ++ suffix).reverse) =
        some (literal, suffix) := by
  simp [decodeSATBinRetainedLiteralStack,
    decodeCNFLiteral_encode_append]

/-- Unary index reconstruction is exact: the first component returned by
the retained-stack decoder is the literal's declared variable index. -/
theorem decodeSATBinRetainedLiteralStack_variable_index
    (literal : CNFLiteral) (suffix : List Bool) :
    (decodeSATBinRetainedLiteralStack
      ((encodeCNFLiteral literal ++ suffix).reverse)).map
        (fun result => result.1.variableIndex) =
      some literal.variableIndex := by
  rw [decodeSATBinRetainedLiteralStack_encode_append]
  simp only [Option.map_some]

/-- The polarity bit is preserved by retained-stack reconstruction. -/
theorem decodeSATBinRetainedLiteralStack_polarity
    (literal : CNFLiteral) (suffix : List Bool) :
    (decodeSATBinRetainedLiteralStack
      ((encodeCNFLiteral literal ++ suffix).reverse)).map
        (fun result => result.1.positive) =
      some literal.positive := by
  rw [decodeSATBinRetainedLiteralStack_encode_append]
  simp only [Option.map_some]

/-- The decoder rejects a physical stack whose stream-order view ends
before the unary delimiter. -/
theorem decodeSATBinRetainedLiteralStack_rejects_missing_delimiter :
    decodeSATBinRetainedLiteralStack [true, true] = none := by
  rfl

/-- The decoder rejects a unary index with a delimiter but no polarity bit. -/
theorem decodeSATBinRetainedLiteralStack_rejects_missing_polarity :
    decodeSATBinRetainedLiteralStack [false] = none := by
  rfl

end IMIA.Complexity
