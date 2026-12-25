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
    | false =>
        intro hmem
        have htrue : D.decide word = true := (D.correct word).2 hmem
        rw [hdec] at htrue
        cases htrue
    | true =>
        exact False.elim (hnot ((D.correct word).1 hdec))

end BinaryPolynomialTimeDecider

def BinaryP (L : BinaryLanguage) : Prop :=
  Nonempty (BinaryPolynomialTimeDecider L)

def binaryP_has_uniform_polynomial_bound
    {L : BinaryLanguage} (D : BinaryPolynomialTimeDecider L) :
    Σ D' : BinaryPolynomialTimeDecider L,
      ∀ word,
        Nonempty (Turing.TM2OutputsInTime D'.machine.tm
          (List.map D'.machine.inputAlphabet.invFun word)
          (some (List.map D'.machine.outputAlphabet.invFun
            (encodeDecisionBit (D'.decide word))))
          (Polynomial.eval word.length D'.machine.time)) :=
  ⟨D, fun word => ⟨D.machine.outputsFun word⟩⟩

end IMIA.Complexity
