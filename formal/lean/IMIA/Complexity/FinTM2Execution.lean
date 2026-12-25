import Mathlib
import Mathlib.Computability.TuringMachine.Computable
import IMIA.Complexity.PolynomialBounds
import IMIA.Complexity.ProgramCostModel

namespace IMIA.Complexity

def finTM2Advance (tm : Turing.FinTM2) (c : tm.Cfg) : tm.Cfg :=
  (tm.step c).getD c

def finTM2RunN (tm : Turing.FinTM2) : ℕ → tm.Cfg → tm.Cfg
  | 0, c => c
  | n + 1, c => finTM2RunN tm n (finTM2Advance tm c)

def FinTM2HaltsAt (tm : Turing.FinTM2) (initial : tm.Cfg) (n : ℕ) : Prop :=
  tm.step (finTM2RunN tm n initial) = none

def FinTM2HaltsWithin (tm : Turing.FinTM2) (initial : tm.Cfg) (bound : ℕ) : Prop :=
  ∃ n, n ≤ bound ∧ FinTM2HaltsAt tm initial n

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

theorem finTM2Advance_of_halted (tm : Turing.FinTM2) (c : tm.Cfg)
    (h : tm.step c = none) :
    finTM2Advance tm c = c := by
  change (Turing.TM2.step tm.m c).getD c = c
  change Turing.TM2.step tm.m c = none at h
  rw [h]
  rfl

theorem finTM2RunN_stable (tm : Turing.FinTM2) (c : tm.Cfg)
    (h : tm.step c = none) (n : ℕ) :
    finTM2RunN tm n c = c := by
  induction n with
  | zero => rfl
  | succ n ih =>
      change finTM2RunN tm n (finTM2Advance tm c) = c
      rw [finTM2Advance_of_halted tm c h]
      exact ih

theorem finTM2RunN_after_halt (tm : Turing.FinTM2) (c : tm.Cfg)
    (m k : ℕ) (h : FinTM2HaltsAt tm c m) :
    finTM2RunN tm (m + k) c = finTM2RunN tm m c := by
  rw [finTM2RunN_add]
  exact finTM2RunN_stable tm _ h k

def finTM2_output_of_output_in_time
    (tm : Turing.FinTM2) (input : List (tm.Γ tm.k₀))
    (output : Option (List (tm.Γ tm.k₁))) (bound : ℕ)
    (h : Turing.TM2OutputsInTime tm input output bound) :
    Turing.TM2Outputs tm input output :=
  Turing.TM2OutputsInTime.toTM2Outputs h

def FinTM2Computes
    (tm : Turing.FinTM2)
    (f : List (tm.Γ tm.k₀) → Option (List (tm.Γ tm.k₁))) : Prop :=
  ∀ input, Nonempty (Turing.TM2Outputs tm input (f input))

def FinTM2RunsWithin
    (tm : Turing.FinTM2)
    (f : List (tm.Γ tm.k₀) → Option (List (tm.Γ tm.k₁)))
    (time : ℕ → ℕ) : Prop :=
  ∀ input, Nonempty (Turing.TM2OutputsInTime tm input (f input) (time input.length))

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
