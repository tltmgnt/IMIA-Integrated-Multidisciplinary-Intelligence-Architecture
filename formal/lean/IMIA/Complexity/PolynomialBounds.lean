import Mathlib

/-!
# W27.47: Explicit polynomial cost bounds

Polynomial growth is represented by a global natural-number bound
  f(n) ≤ c * (n + 1)^k.
The successor avoids a zero-input corner case. This file proves closure under
pointwise domination, addition, multiplication, and composition. The separate
monotonicity condition in PolyTime makes composition of time bounds explicit.

This is a growth model only: it does not assert that a function is computable,
nor does it identify a function with the running time of a concrete machine.
-/

namespace IMIA.Complexity

/-- A function on input lengths is polynomially bounded by one fixed monomial. -/
def IsPolyBounded (f : ℕ → ℕ) : Prop :=
  ∃ c k : ℕ, ∀ n, f n ≤ c * (n + 1) ^ k

theorem IsPolyBounded.mono {f g : ℕ → ℕ}
    (hf : IsPolyBounded f) (hgf : ∀ n, g n ≤ f n) :
    IsPolyBounded g := by
  obtain ⟨c, k, hc⟩ := hf
  exact ⟨c, k, fun n => (hgf n).trans (hc n)⟩

theorem isPolyBounded_const (m : ℕ) :
    IsPolyBounded (fun _ : ℕ => m) :=
  ⟨m, 0, fun n => by simp⟩

theorem isPolyBounded_id : IsPolyBounded id :=
  ⟨1, 1, fun n => by simp⟩

theorem IsPolyBounded.add {f g : ℕ → ℕ}
    (hf : IsPolyBounded f) (hg : IsPolyBounded g) :
    IsPolyBounded (fun n => f n + g n) := by
  obtain ⟨c₁, k₁, h₁⟩ := hf
  obtain ⟨c₂, k₂, h₂⟩ := hg
  refine ⟨c₁ + c₂, max k₁ k₂, fun n => ?_⟩
  have e₁ : (n + 1) ^ k₁ ≤ (n + 1) ^ max k₁ k₂ :=
    Nat.pow_le_pow_right (Nat.succ_pos n) (le_max_left _ _)
  have e₂ : (n + 1) ^ k₂ ≤ (n + 1) ^ max k₁ k₂ :=
    Nat.pow_le_pow_right (Nat.succ_pos n) (le_max_right _ _)
  calc
    f n + g n ≤ c₁ * (n + 1) ^ k₁ + c₂ * (n + 1) ^ k₂ :=
      Nat.add_le_add (h₁ n) (h₂ n)
    _ ≤ c₁ * (n + 1) ^ max k₁ k₂ + c₂ * (n + 1) ^ max k₁ k₂ :=
      Nat.add_le_add (Nat.mul_le_mul_left _ e₁) (Nat.mul_le_mul_left _ e₂)
    _ = (c₁ + c₂) * (n + 1) ^ max k₁ k₂ := by ring

theorem IsPolyBounded.mul {f g : ℕ → ℕ}
    (hf : IsPolyBounded f) (hg : IsPolyBounded g) :
    IsPolyBounded (fun n => f n * g n) := by
  obtain ⟨c₁, k₁, h₁⟩ := hf
  obtain ⟨c₂, k₂, h₂⟩ := hg
  refine ⟨c₁ * c₂, k₁ + k₂, fun n => ?_⟩
  calc
    f n * g n ≤ (c₁ * (n + 1) ^ k₁) * (c₂ * (n + 1) ^ k₂) :=
      Nat.mul_le_mul (h₁ n) (h₂ n)
    _ = c₁ * c₂ * (n + 1) ^ (k₁ + k₂) := by rw [pow_add]; ring

/-- Polynomially bounded functions compose when the outer function is monotone. -/
theorem IsPolyBounded.comp {f g : ℕ → ℕ}
    (hf : IsPolyBounded f) (hg : IsPolyBounded g)
    (hgmono : Monotone g) :
    IsPolyBounded (fun n => g (f n)) := by
  obtain ⟨c₁, k₁, h₁⟩ := hf
  obtain ⟨c₂, k₂, h₂⟩ := hg
  refine ⟨c₂ * (c₁ + 1) ^ k₂, k₁ * k₂, fun n => ?_⟩
  calc
    g (f n) ≤ g (c₁ * (n + 1) ^ k₁) := hgmono (h₁ n)
    _ ≤ c₂ * (c₁ * (n + 1) ^ k₁ + 1) ^ k₂ := h₂ _
    _ ≤ c₂ * ((c₁ + 1) * (n + 1) ^ k₁) ^ k₂ := by
      refine Nat.mul_le_mul_left _ (Nat.pow_le_pow_left ?_ _)
      have hpow : 1 ≤ (n + 1) ^ k₁ :=
        Nat.one_le_pow _ _ (Nat.succ_pos n)
      calc
        c₁ * (n + 1) ^ k₁ + 1 ≤ c₁ * (n + 1) ^ k₁ + (n + 1) ^ k₁ :=
          Nat.add_le_add_left hpow _
        _ = (c₁ + 1) * (n + 1) ^ k₁ := by ring
    _ = c₂ * (c₁ + 1) ^ k₂ * (n + 1) ^ (k₁ * k₂) := by
      rw [Nat.mul_pow, ← pow_mul]
      ring

/-- A time bound is polynomially bounded and nondecreasing. -/
structure PolyTime (t : ℕ → ℕ) : Prop where
  poly : IsPolyBounded t
  mono : Monotone t

namespace PolyTime

variable {t u : ℕ → ℕ}

theorem add (ht : PolyTime t) (hu : PolyTime u) :
    PolyTime (fun n => t n + u n) :=
  ⟨ht.poly.add hu.poly, fun _ _ h =>
    Nat.add_le_add (ht.mono h) (hu.mono h)⟩

theorem addConst (ht : PolyTime t) (c : ℕ) :
    PolyTime (fun n => t n + c) :=
  ⟨ht.poly.add (isPolyBounded_const c),
    fun _ _ h => Nat.add_le_add_right (ht.mono h) c⟩

theorem comp (ht : PolyTime t) (hu : PolyTime u) :
    PolyTime (fun n => u (t n)) :=
  ⟨ht.poly.comp hu.poly hu.mono,
    fun _ _ h => hu.mono (ht.mono h)⟩

end PolyTime

theorem polyTime_const (c : ℕ) : PolyTime (fun _ : ℕ => c) :=
  ⟨isPolyBounded_const c, fun _ _ _ => le_rfl⟩

theorem polyTime_id_add (c : ℕ) :
    PolyTime (fun n => n + c) :=
  ⟨isPolyBounded_id.add (isPolyBounded_const c),
    fun _ _ h => Nat.add_le_add_right h c⟩

end IMIA.Complexity
