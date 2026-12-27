import Mathlib

/-!
# D11-R02: independent quantifier normalization

This file proves only an equivalence between two asymptotic lower-bound
formulations for one fixed size function. It does not establish either
lower-bound premise for the 3SAT circuit-size function.
-/

namespace IMIA.PvsNP

/-- Canonical all-exponents, all-sufficiently-large-length lower-bound form. -/
def CanonicalLowerBound (s : ℕ → ℕ) : Prop :=
  ∀ k : ℕ, 1 ≤ k →
    ∃ N : ℕ, ∀ n : ℕ, N ≤ n → n ^ k < s n

/-- Constant-strengthened form with an arbitrary positive real multiplier. -/
def StrengthenedLowerBound (s : ℕ → ℕ) : Prop :=
  ∀ k : ℕ, 1 ≤ k →
    ∀ c : ℝ, 0 < c →
      ∃ N : ℕ, ∀ n : ℕ, N ≤ n →
        c * ((n : ℝ) + 1) ^ k < (s n : ℝ)

/-- The constant-strengthened form implies the canonical form by c = 1. -/
theorem strengthened_implies_canonical
    (s : ℕ → ℕ)
    (h : StrengthenedLowerBound s) :
    CanonicalLowerBound s := by
  intro k hk
  obtain ⟨N, hN⟩ := h k hk 1 (by norm_num)
  refine ⟨N, ?_⟩
  intro n hn
  have hmono : (n : ℝ) ^ k ≤ ((n : ℝ) + 1) ^ k := by
    gcongr
    linarith
  have hstrictReal : ((n : ℝ) + 1) ^ k < (s n : ℝ) := by
    simpa using hN n hn
  have hmonoNat : (n : ℝ) ^ k ≤ ((n : ℝ) + 1) ^ k := hmono
  exact_mod_cast lt_of_le_of_lt hmonoNat hstrictReal

/--
The canonical form implies the constant-strengthened form.

For fixed k,c, use the canonical bound at exponent k+1. Choose a natural
threshold N above both its threshold and c*2^k. For n≥N≥1,
(n+1)^k ≤ 2^k*n^k and c*2^k<n, hence
c*(n+1)^k ≤ c*2^k*n^k < n^(k+1) < s(n).
-/
theorem canonical_implies_strengthened
    (s : ℕ → ℕ)
    (h : CanonicalLowerBound s) :
    StrengthenedLowerBound s := by
  intro k hk c hc
  obtain ⟨N₁, hN₁⟩ := h (k + 1) (by omega)
  obtain ⟨N₂, hN₂⟩ := exists_nat_gt (c * (2 : ℝ) ^ k)
  let N := max N₁ (max N₂ 1)
  refine ⟨N, ?_⟩
  intro n hn
  have hnN₁ : N₁ ≤ n := le_trans (le_max_left _ _) hn
  have hnN₂ : N₂ ≤ n := le_trans (le_max_left _ _) (le_trans (le_max_right _ _) hn)
  have hnOne : 1 ≤ n := le_trans (le_max_right _ _) (le_trans (le_max_right _ _) hn)
  have hnLarge : c * (2 : ℝ) ^ k < (n : ℝ) := by
    exact lt_of_lt_of_le hN₂ (by exact_mod_cast hnN₂)
  have hnReal : (1 : ℝ) ≤ (n : ℝ) := by exact_mod_cast hnOne
  have hsum : (n : ℝ) + 1 ≤ 2 * (n : ℝ) := by nlinarith
  have hpow : ((n : ℝ) + 1) ^ k ≤ (2 : ℝ) ^ k * (n : ℝ) ^ k := by
    calc
      ((n : ℝ) + 1) ^ k ≤ (2 * (n : ℝ)) ^ k := by gcongr
      _ = (2 : ℝ) ^ k * (n : ℝ) ^ k := by rw [mul_pow]
  have hpowpos : 0 < (n : ℝ) ^ k := pow_pos (by positivity) _
  have hmul : (c * (2 : ℝ) ^ k) * (n : ℝ) ^ k <
      (n : ℝ) * (n : ℝ) ^ k :=
    mul_lt_mul_of_pos_right hnLarge hpowpos
  have hN := hN₁ n hnN₁
  calc
    c * ((n : ℝ) + 1) ^ k ≤ c * ((2 : ℝ) ^ k * (n : ℝ) ^ k) :=
      mul_le_mul_of_nonneg_left hpow hc.le
    _ = (c * (2 : ℝ) ^ k) * (n : ℝ) ^ k := by ring
    _ < (n : ℝ) * (n : ℝ) ^ k := hmul
    _ = (n : ℝ) ^ (k + 1) := by
      rw [pow_succ]
      exact mul_comm _ _
    _ < (s n : ℝ) := by exact_mod_cast hN

/-- Exact equivalence, for a fixed size function and fixed indexing. -/
theorem lower_bound_quantifier_forms_iff (s : ℕ → ℕ) :
    CanonicalLowerBound s ↔ StrengthenedLowerBound s :=
  ⟨canonical_implies_strengthened s, strengthened_implies_canonical s⟩

end IMIA.PvsNP
