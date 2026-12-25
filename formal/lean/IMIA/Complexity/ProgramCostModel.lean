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
  run : Program → Input → Config → Output → Config → ℕ → Prop
  /-- Two runs from the same program, input, and initial configuration
      cannot disagree on output or final configuration. -/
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
      starts in the first program's final configuration, and the composed
      cost is the sum of both costs plus a fixed composition overhead. -/
  composition_overhead : ℕ
  compose_run_iff :
    ∀ {p q x c z c' n},
      run (compose p q) x c z c' n ↔
        ∃ y c₁ n₁ n₂,
          run p x c y c₁ n₁ ∧
          run q y c₁ z c' n₂ ∧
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
    y₁ = y₂ ∧ c₁ = c₂ :=
  (M.run_deterministic h₁ h₂).1 ∧ (M.run_deterministic h₁ h₂).2.1

/-- The identity program has a constant zero execution bound. -/
theorem identity_has_poly_time_bound :
    M.HasPolyTimeBound M.identityProgram := by
  refine ⟨fun _ => 0, polyTime_const 0, ?_⟩
  intro x c y c' n h
  have hdet := M.run_deterministic h (M.identity_run x c)
  have hn : n = 0 := hdet.2.2
  simpa [hn]

/-- If both stages have polynomial bounds, sequential composition has
    a polynomial bound. The output-size law transfers the second stage's
    input length to at most input length plus first-stage time. -/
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
    hu.comp inputAndFirst
  let total : PolyTime (fun n => u (n + t n) + t n + M.composition_overhead) :=
    (secondStage.add ht).addConst M.composition_overhead
  refine ⟨fun n => u (n + t n) + t n + M.composition_overhead, total, ?_⟩
  intro x c z c' n hrun
  obtain ⟨y, c₁, n₁, n₂, hfirst, hsecond, hcost⟩ :=
    (M.compose_run_iff).mp hrun
  have hn₁ : n₁ ≤ t (M.inputSize x) := hpt hfirst
  have hsize : M.outputSize y ≤ M.inputSize x + t (M.inputSize x) :=
    (M.output_size_bound hfirst).trans
      (Nat.add_le_add_left hn₁ (M.inputSize x))
  have hn₂ : n₂ ≤ u (M.outputSize y) := hqu hsecond
  have hn₂' : n₂ ≤ u (M.inputSize x + t (M.inputSize x)) :=
    hn₂.trans (hu.mono hsize)
  rw [hcost]
  omega

end ProgramCostModel
end IMIA.Complexity
