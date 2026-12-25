import Mathlib
import Mathlib.Computability.TuringMachine.Computable

/-!
# W27.50: binary decision languages and polynomial-time deciders

A decision problem is represented as a set of finite bit strings. A
polynomial-time decider packages a total Boolean decision function, its
exact language-correctness specification, and a Mathlib FinTM2
implementation with a polynomial bound measured against input length.

The input encoding is the identity on binary words. The output encoding
is exactly one bit. Runtime evidence is retained as a time-bounded
execution witness, not merely as a finite sample.
-/

namespace IMIA.Complexity

/-- A binary decision problem is a language of finite Boolean words. -/
abbrev BinaryLanguage := Set (List Bool)

/-- The output code for a Boolean decision is exactly one bit. -/
def encodeDecisionBit (b : Bool) : List Bool := [b]

/-- A binary-language decider with exact semantic correctness and a
Mathlib FinTM2 implementation running in polynomial time. -/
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

/-- The polynomial supplied by the machine's time-complexity witness. -/
def runtimePolynomial : Polynomial ℕ := D.machine.time

/-- The machine's actual execution witness for a given input word.
This is a witness-valued definition, not a theorem in Prop. -/
def outputs_decision_within_time (word : List Bool) :
    Turing.TM2OutputsInTime D.machine.tm
      (List.map D.machine.inputAlphabet.invFun word)
      (some (List.map D.machine.outputAlphabet.invFun
        (encodeDecisionBit (D.decide word))))
      (Polynomial.eval word.length D.machine.time) :=
  D.machine.outputsFun word

/-- Acceptance is exactly language membership. -/
theorem accepts_iff_mem (word : List Bool) :
    D.decide word = true ↔ word ∈ L :=
  D.correct word

/-- Rejection is exactly non-membership. -/
theorem rejects_iff_not_mem (word : List Bool) :
    D.decide word = false ↔ word ∉ L := by
  constructor
  · intro hfalse hmem
    have htrue : D.decide word = true := (D.correct word).2 hmem
    rw [hfalse] at htrue
    cases htrue
  · intro hnot
    cases hdec : D.decide word with
    | false => rfl
    | true =>
        exact False.elim (hnot ((D.correct word).1 hdec))

end BinaryPolynomialTimeDecider

/-- A language is in binary P when it has a correct Boolean decider
with a uniform polynomial-time FinTM2 witness. -/
def BinaryP (L : BinaryLanguage) : Prop :=
  Nonempty (BinaryPolynomialTimeDecider L)

/-- Given the actual decider witness, expose its pointwise execution
witnesses in a dependent pair. This function deliberately accepts the
data-bearing decider rather than eliminating a Prop-valued Nonempty
proof into Type. -/
def binaryP_has_uniform_polynomial_bound
    {L : BinaryLanguage} (D : BinaryPolynomialTimeDecider L) :
    Σ D' : BinaryPolynomialTimeDecider L,
      ∀ word,
        Turing.TM2OutputsInTime D'.machine.tm
          (List.map D'.machine.inputAlphabet.invFun word)
          (some (List.map D'.machine.outputAlphabet.invFun
            (encodeDecisionBit (D'.decide word))))
          (Polynomial.eval word.length D'.machine.time) :=
  ⟨D, fun word => D.machine.outputsFun word⟩

end IMIA.Complexity
