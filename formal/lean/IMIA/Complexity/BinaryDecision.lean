import Mathlib
import Mathlib.Computability.TuringMachine.Computable

namespace IMIA.Complexity

abbrev BinaryLanguage := Set (List Bool)
def encodeDecisionBit (b : Bool) : List Bool := [b]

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

def runtimePolynomial : Polynomial ℕ := D.machine.time

/-- The concrete time-bounded execution witness for an input.
This is data in Type, so it is intentionally a definition. -/
def outputs_decision_within_time (word : List Bool) :
    Turing.TM2OutputsInTime D.machine.tm
      (List.map D.machine.inputAlphabet.invFun word)
      (some (List.map D.machine.outputAlphabet.invFun
        (encodeDecisionBit (D.decide word))))
      (Polynomial.eval word.length D.machine.time) :=
  D.machine.outputsFun word

theorem accepts_iff_mem (word : List Bool) :
    D.decide word = true ↔ word ∈ L :=
  D.correct word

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

/-- Binary P is proposition-valued: it asserts existence of a decider. -/
def BinaryP (L : BinaryLanguage) : Prop :=
  Nonempty (BinaryPolynomialTimeDecider L)

/-- Given a concrete decider, return that decider together with its
pointwise time-bounded execution witnesses. The second component is
data-valued (Type), not wrapped in Nonempty (which would be Prop). -/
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
