import Mathlib
import Mathlib.Computability.TuringMachine.Computable
import IMIA.Complexity.PolynomialBounds
import IMIA.Complexity.ProgramCostModel

/-!
# W27.49: FinTM2 execution traces and exact halting-time semantics

This module builds on Mathlib's finite bundled TM2 machine. It makes the
one-step transition relation, totalized execution iterator, and exact
halting-time predicate explicit, then proves trace composition and
post-halting stability.

This is a semantic bridge, not a new proof that a particular algorithm has
a polynomial runtime. Polynomial-time claims still require a uniform bound
for every encoded input and a machine-output correctness proof.
-/

namespace IMIA.Complexity

/-- One totalized transition: terminal configurations remain unchanged. -/
def finTM2Advance (tm : Turing.FinTM2) (c : tm.Cfg) : tm.Cfg :=
  (tm.step c).getD c

/-- Configuration reached after exactly n transition opportunities.
After halting, the configuration is held fixed. -/
def finTM2RunN (tm : Turing.FinTM2) : ℕ → tm.Cfg → tm.Cfg
  | 0, c => c
  | n + 1, c => finTM2RunN tm n (finTM2Advance tm c)

/-- Exact halting at step n: after n transitions the machine has no
next transition. This is an exact semantic predicate, not a sampled test. -/
def FinTM2HaltsAt (tm : Turing.FinTM2) (initial : tm.Cfg) (n : ℕ) : Prop :=
  tm.step (finTM2RunN tm n initial) = none

/-- Halting within a supplied semantic bound. The bound is a parameter in
the proposition; it is not accepted as evidence of an unrestricted theorem. -/
def FinTM2HaltsWithin (tm : Turing.FinTM2) (initial : tm.Cfg) (bound : ℕ) : Prop :=
  ∃ n, n ≤ bound ∧ FinTM2HaltsAt tm initial n

/-- The execution iterator decomposes at any intermediate time. -/
theorem finTM2RunN_add (tm : Turing.FinTM2) (m n : ℕ) (c : tm.Cfg) :
    finTM2RunN tm (m + n) c =
      finTM2RunN tm n (finTM2RunN tm m c) := by
  induction m generalizing c with
  | zero => simp [finTM2RunN]
  | succ m ih =>
      calc
        finTM2RunN tm (Nat.succ m + n) c =
            finTM2RunN tm (m + n) (finTM2Advance tm c) := by
              rw [Nat.succ_add]
              rfl
        _ = finTM2RunN tm n (finTM2RunN tm m (finTM2Advance tm c)) :=
              ih (finTM2Advance tm c)
        _ = finTM2RunN tm n (finTM2RunN tm (Nat.succ m) c) := rfl

/-- A halted configuration is a fixed point of the totalized step. -/
theorem finTM2Advance_of_halted (tm : Turing.FinTM2) (c : tm.Cfg)
    (h : tm.step c = none) :
    finTM2Advance tm c = c := by
  change Turing.TM2.step tm.m c = none at h
  simp [finTM2Advance, h]

/-- Once a machine has halted, every later iterator state is unchanged. -/
theorem finTM2RunN_stable (tm : Turing.FinTM2) (c : tm.Cfg)
    (h : tm.step c = none) (n : ℕ) :
    finTM2RunN tm n c = c := by
  change Turing.TM2.step tm.m c = none at h
  induction n with
  | zero => rfl
  | succ n ih =>
      simp [finTM2RunN, finTM2Advance, h, ih]

/-- If a run has halted at step m, all later run states equal the
configuration at step m. -/
theorem finTM2RunN_after_halt (tm : Turing.FinTM2) (c : tm.Cfg)
    (m k : ℕ) (h : FinTM2HaltsAt tm c m) :
    finTM2RunN tm (m + k) c = finTM2RunN tm m c := by
  rw [finTM2RunN_add]
  exact finTM2RunN_stable tm _ h k

/-- Mathlib's time-bounded output witness forgets to the unbounded
output witness. This keeps correctness and time evidence distinct. -/
theorem finTM2_output_of_output_in_time
    (tm : Turing.FinTM2) (input : List (tm.Γ tm.k₀))
    (output : Option (List (tm.Γ tm.k₁))) (bound : ℕ)
    (h : Turing.TM2OutputsInTime tm input output bound) :
    Turing.TM2Outputs tm input output :=
  Turing.TM2OutputsInTime.toTM2Outputs h

/-- The machine-output correctness predicate for a fixed finite TM2. -/
def FinTM2Computes
    (tm : Turing.FinTM2)
    (f : List (tm.Γ tm.k₀) → Option (List (tm.Γ tm.k₁))) : Prop :=
  ∀ input, Turing.TM2Outputs tm input (f input)

/-- A uniform natural-number time bound for the fixed TM2 machine.
This is deliberately separate from FinTM2Computes. -/
def FinTM2RunsWithin
    (tm : Turing.FinTM2)
    (f : List (tm.Γ tm.k₀) → Option (List (tm.Γ tm.k₁)))
    (time : ℕ → ℕ) : Prop :=
  ∀ input, Turing.TM2OutputsInTime tm input (f input) (time input.length)

/-- A time-bounded implementation includes both output correctness and
a uniform bound. It does not by itself assert that time is polynomial. -/
def FinTM2ComputesWithin
    (tm : Turing.FinTM2)
    (f : List (tm.Γ tm.k₀) → Option (List (tm.Γ tm.k₁)))
    (time : ℕ → ℕ) : Prop :=
  FinTM2Computes tm f ∧ FinTM2RunsWithin tm f time

theorem FinTM2ComputesWithin.computes
    (tm : Turing.FinTM2)
    (f : List (tm.Γ tm.k₀) → Option (List (tm.Γ tm.k₁)))
    (time : ℕ → ℕ)
    (h : FinTM2ComputesWithin tm f time) :
    FinTM2Computes tm f :=
  h.1

end IMIA.Complexity
