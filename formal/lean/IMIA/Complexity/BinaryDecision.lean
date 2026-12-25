import Mathlib
import Mathlib.Computability.TuringMachine.Computable
import IMIA.Complexity.FinTM2Execution

/-!
# W27.50: binary decision languages and polynomial-time deciders

A decision problem is represented as a set of finite bit strings. A
polynomial-time decider packages (1) a total Boolean decision function,
(2) its exact language-correctness specification, and (3) a Mathlib
FinTM2 implementation whose single polynomial bound is measured against
the length of the encoded input.

The output encoding is the one-bit code [b]. The input encoding is the
identity on bit strings. The machine field therefore supplies an actual
time-bounded output witness, not a finite sample or an unbounded claim.
-/

namespace IMIA.Complexity

/-- A binary decision problem is a language of finite Boolean words. -/
abbrev BinaryLanguage := Set (List Bool)

/-- The output code for a Boolean decision is exactly one bit. -/
def encodeDecisionBit (b : Bool) : List Bool := [b]

/-- A decider for a binary language, with exact semantic correctness and
a Mathlib FinTM2 implementation whose runtime is polynomial in input length. -/
structure BinaryPolynomialTimeDecider (L : BinaryLanguage) where
  decide : List Bool → Bool
  correct : ∀ word, decide word = true ↔ word ∈ L
  machine :
    Turing.TM2ComputableInPolyTime
      (fun word : List Bool => word)
      encodeDecisionBit
      decide

namespace BinaryPolynomialTimeDecider

variable {L : BinaryLanguage} (D : BinaryPolynomialTimeDecider L)

/-- The polynomial runtime bound supplied by the actual machine witness. -/
def runtimePolynomial : Polynomial ℕ := D.machine.time

/-- The machine computes the decision function with a time bound evaluated
at the length of the binary input word. -/
theorem outputs_decision_within_time (word : List Bool) :
    Turing.TM2OutputsInTime D.machine.tm
      (List.map D.machine.inputAlphabet.invFun word)
      (some (List.map D.machine.outputAlphabet.invFun
        (encodeDecisionBit (D.decide word))))
      ((D.runtimePolynomial).eval word.length) := by
  simpa [runtimePolynomial, encodeDecisionBit] using D.machine.outputsFun word

/-- The semantic acceptance result is exactly membership in the language. -/
theorem accepts_iff_mem (word : List Bool) :
    D.decide word = true ↔ word ∈ L :=
  D.correct word

/-- Rejection is exactly non-membership, since the decision function is Boolean. -/
theorem rejects_iff_not_mem (word : List Bool) :
    D.decide word = false ↔ word ∉ L := by
  cases h : D.decide word <;> simp [h, D.correct word]

end BinaryPolynomialTimeDecider

/-- A language is in the machine-based binary P class when it has a
correct Boolean decider with a uniform polynomial-time FinTM2 witness. -/
def BinaryP (L : BinaryLanguage) : Prop :=
  Nonempty (BinaryPolynomialTimeDecider L)

/-- The machine's polynomial bound is uniform: the same polynomial is
used for every input word, with only its length supplied as the argument. -/
theorem binaryP_has_uniform_polynomial_bound
    {L : BinaryLanguage} (h : BinaryP L) :
    ∃ D : BinaryPolynomialTimeDecider L,
      ∀ word,
        Turing.TM2OutputsInTime D.machine.tm
          (List.map D.machine.inputAlphabet.invFun word)
          (some (List.map D.machine.outputAlphabet.invFun
            (encodeDecisionBit (D.decide word))))
          (D.machine.time.eval word.length) := by
  obtain ⟨D⟩ := h
  refine ⟨D, ?_⟩
  intro word
  simpa [encodeDecisionBit] using D.machine.outputsFun word

end IMIA.Complexity
