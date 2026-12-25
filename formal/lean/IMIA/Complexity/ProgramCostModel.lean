import Mathlib
import IMIA.Complexity.PolynomialBounds

/-!
# W27.48: Operational program semantics and polynomial cost composition

This module supplies an explicit *interface* for program execution. A run
records its input, initial and final configurations, output, and exact natural
number step count. The model states determinism, an output-size bound, an
identity program, and a sequential-composition law.

The interface is not itself a concrete Turing-machine transition system.
A concrete machine semantics must instantiate these fields and prove their
laws. Polynomial growth alone is not treated as computability or execution.
-/

namespace IMIA.Complexity

universe u v w z

/-- An operational cost model with exact-step execution records. -/
structure ProgramCostModel where
  Program : Type u
  Config : Type v
  Input : Type w
  Output : Type z
  inputSize : Input → ℕ
  outputSize : Output → ℕ
  /-- Convert an intermediate output into the input representation accepted
      by the next program in a sequential composition. -/
  outputToInput : Output → Input
  /-- The conversion to the next stage's input does not increase the
      represented size beyond the recorded output size. -/
  outputToInput_size_bound :
    ∀ y, inputSize (outputToInput y) ≤ outputSize y
  run : Program → Input → Config → Output → Config → ℕ → Prop
  /-- Two runs from the same program, input, and initial configuration
      cannot disagree on output, final configuration, or exact cost. -/
  run_deterministic :
    ∀ {p x c y₁ c₁ n₁ y₂ c₂ n₂},
      run p x c y₁ c₁ n₁ →
      run p x c y₂ c₂ n₂ →
      y₁ = y₂ ∧ c₁ = c₂ ∧ n₁ = n₂
  /-- Writing an output requires enough steps to account for its size,
      up to the supplied input-size convention. -/
  output_size_bound :
    ∀ {p x c y c' n}, run p x c y c' n →
      outputSize y ≤ inputSize x + n
  identityProgram : Program
  identityOutput : Input → Output
  identityConfig : Config → Config
  identity_run :
    ∀ x c, run identityProgram x c (identityOutput x) (identityConfig c) 0
  compose : Program → Program → Program
  /-- Sequential composition is characterized exactly: the second program
      starts in the first program's final configuration, and its input is
      the explicit conversion of the first program's output. -/
  composition_overhead : ℕ
  compose_run_iff :
    ∀ {p q x c z c' n},
      run (compose p q) x c z c' n ↔
        ∃ y c₁ n₁ n₂,
          run p x c y c₁ n₁ ∧
          run q (outputToInput y) c₁ z c' n₂ ∧
          n = n₁ + n₂ + composition_overhead

namespace ProgramCostModel

variable (M : ProgramCostModel)

/-- A uniform polynomial upper bound for every execution of a program,
    over every input and initial configuration. This does not assert that
    the program halts on every input. -/
def HasPolyTimeBound (p : M.Program) : Prop :=
  ∃ t : ℕ → ℕ, PolyTime t ∧
    ∀ {x c y c' n}, M.run p x c y c' n →
      n ≤ t (M.inputSize x)

/-- Total functional computation, stated separately from its time bound. -/
def Computes (p : M.Program) (f : M.Input → M.Output) : Prop :=
  ∀ x c, ∃ c' n, M.run p x c (f x) c' n

/-- Total computation together with a uniform polynomial execution bound. -/
def ComputesInPolyTime (p : M.Program) (f : M.Input → M.Output) : Prop :=
  M.Computes p f ∧ M.HasPolyTimeBound p

theorem output_unique {p : M.Program} {x : M.Input} {c : M.Config}
    {y₁ y₂ : M.Output} {c₁ c₂ : M.Config} {n₁ n₂ : ℕ}
    (h₁ : M.run p x c y₁ c₁ n₁)
    (h₂ : M.run p x c y₂ c₂ n₂) :
    y₁ = y₂ ∧ c₁ = c₂ := by
  obtain ⟨hout, hconfig, _hcost⟩ := M.run_deterministic h₁ h₂
  exact ⟨hout, hconfig⟩

/-- The identity program has a constant zero execution bound. -/
theorem identity_has_poly_time_bound :
    M.HasPolyTimeBound M.identityProgram := by
  refine ⟨fun _ => 0, polyTime_const 0, ?_⟩
  intro x c y c' n h
  have hdet := M.run_deterministic h (M.identity_run x c)
  omega

/-- If both stages have polynomial bounds, sequential composition has
    a polynomial bound. The output-size law and explicit representation
    conversion transfer the second stage's input length to at most the
    original input length plus first-stage time. -/
theorem compose_has_poly_time_bound
    {p q : M.Program}
    (hp : M.HasPolyTimeBound p)
    (hq : M.HasPolyTimeBound q) :
    M.HasPolyTimeBound (M.compose p q) := by
  obtain ⟨t, ht, hpt⟩ := hp
  obtain ⟨u, hu, hqu⟩ := hq
  let idTime : PolyTime id :=
    ⟨isPolyBounded_id, fun _ _ h => h⟩
  let inputAndFirst : PolyTime (fun n => n + t n) :=
    idTime.add ht
  let secondStage : PolyTime (fun n => u (n + t n)) :=
    inputAndFirst.comp hu
  let total : PolyTime (fun n => u (n + t n) + t n + M.composition_overhead) :=
    (secondStage.add ht).addConst M.composition_overhead
  refine ⟨fun n => u (n + t n) + t n + M.composition_overhead, total, ?_⟩
  intro x c z c' n hrun
  obtain ⟨y, c₁, n₁, n₂, hfirst, hsecond, hcost⟩ :=
    (M.compose_run_iff).mp hrun
  have hn₁ : n₁ ≤ t (M.inputSize x) := hpt hfirst
  have houtputSize :
      M.outputSize y ≤ M.inputSize x + t (M.inputSize x) := by
    calc
      M.outputSize y ≤ M.inputSize x + n₁ :=
        M.output_size_bound hfirst
      _ ≤ M.inputSize x + t (M.inputSize x) :=
        Nat.add_le_add_left hn₁ (M.inputSize x)
  have hnextInputSize :
      M.inputSize (M.outputToInput y) ≤
        M.inputSize x + t (M.inputSize x) :=
    (M.outputToInput_size_bound y).trans houtputSize
  have hn₂ : n₂ ≤ u (M.inputSize (M.outputToInput y)) := hqu hsecond
  have hn₂' :
      n₂ ≤ u (M.inputSize x + t (M.inputSize x)) :=
    hn₂.trans (hu.mono hnextInputSize)
  rw [hcost]
  calc
    n₁ + n₂ + M.composition_overhead ≤
        t (M.inputSize x) + u (M.inputSize x + t (M.inputSize x)) +
          M.composition_overhead :=
      Nat.add_le_add_right (Nat.add_le_add hn₁ hn₂')
        M.composition_overhead
    _ = u (M.inputSize x + t (M.inputSize x)) +
          t (M.inputSize x) + M.composition_overhead := by omega

end ProgramCostModel
end IMIA.Complexity
