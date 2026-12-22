import IMIA.PolynomialEquivalence
import IMIA.CanonicalCoefficients

namespace IMIA

/-- Canonical coefficient function of the polynomial interpreted from a
finite, constant-term-first coefficient list. -/
noncomputable def finiteListCanonicalCoefficientFunction (coefficients : List ℤ) : ℕ → ℤ :=
  canonicalCoefficientFunction (imiaListPolynomial coefficients)

/-- The finite-list interpretation is represented faithfully by its complete
coefficient function. This is an object-level semantic bridge, not a claim that
arbitrary list syntax is injective. -/
theorem finiteList_coefficient_function_eq_iff
    (a b : List ℤ) :
    finiteListCanonicalCoefficientFunction a =
      finiteListCanonicalCoefficientFunction b ↔
      imiaListPolynomial a = imiaListPolynomial b := by
  exact canonicalCoefficientFunction_eq_iff
    (imiaListPolynomial a) (imiaListPolynomial b)

/-- For finite coefficient lists, equality at every integer is equivalent to
equality of the interpreted polynomial objects. No finite sample is used as a
substitute for the universal premise. -/
theorem finiteList_integer_semantics_iff
    (a b : List ℤ) :
    (∀ x : ℤ, imiaListEval a x = imiaListEval b x) ↔
      imiaListPolynomial a = imiaListPolynomial b := by
  constructor
  · exact imia_list_translation_reflects a b
  · intro h x
    have heval := congrArg (fun p : Polynomial ℤ => p.eval x) h
    simpa [eval_imiaListPolynomial] using heval

end IMIA
