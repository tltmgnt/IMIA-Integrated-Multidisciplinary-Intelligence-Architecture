import Mathlib

namespace IMIA

/-- The complete coefficient function is the canonical semantic representation
of a polynomial over the integers. Its finite support is inherited from the
polynomial object. -/
def canonicalCoefficientFunction (p : Polynomial ℤ) : ℕ → ℤ :=
  fun n => p.coeff n

/-- Polynomial extensionality: equality of every coefficient determines the
polynomial object. -/
theorem polynomial_eq_of_all_coefficients_eq {p q : Polynomial ℤ}
    (h : ∀ n : ℕ, p.coeff n = q.coeff n) : p = q := by
  ext n
  exact h n

/-- The canonical coefficient-function representation is injective. -/
theorem canonicalCoefficientFunction_injective :
    Function.Injective canonicalCoefficientFunction := by
  intro p q h
  apply polynomial_eq_of_all_coefficients_eq
  intro n
  exact congrFun h n

/-- Equality of canonical coefficient functions is equivalent to equality of
the represented polynomial objects. -/
theorem canonicalCoefficientFunction_eq_iff (p q : Polynomial ℤ) :
    canonicalCoefficientFunction p = canonicalCoefficientFunction q ↔ p = q := by
  constructor
  · intro h
    apply polynomial_eq_of_all_coefficients_eq
    intro n
    exact congrFun h n
  · intro h
    cases h
    rfl

/-- Polynomial objects have finite coefficient support. -/
theorem canonicalCoefficientFunction_finite_support (p : Polynomial ℤ) :
    {n : ℕ | canonicalCoefficientFunction p n ≠ 0}.Finite := by
  apply Set.Finite.subset p.support.finite_toSet
  intro n hn
  exact (Polynomial.mem_support_iff).2 (by
    simpa [canonicalCoefficientFunction] using hn)

end IMIA
