import Mathlib

namespace IMIA

/-- Horner evaluation of a finite coefficient list (constant coefficient first). -/
def imiaListEval : List ℤ → ℤ → ℤ
  | [], _ => 0
  | a :: rest, x => imiaListEval rest x * x + a

/-- Interpret a coefficient list as a genuine polynomial object over the integers. -/
noncomputable def imiaListPolynomial : List ℤ → Polynomial ℤ
  | [] => 0
  | a :: rest => Polynomial.C a + Polynomial.X * imiaListPolynomial rest

/-- The polynomial interpretation agrees with the list's Horner semantics. -/
theorem eval_imiaListPolynomial (coefficients : List ℤ) (x : ℤ) :
    (imiaListPolynomial coefficients).eval x = imiaListEval coefficients x := by
  induction coefficients with
  | nil =>
      simp [imiaListPolynomial, imiaListEval]
  | cons a rest ih =>
      simp [imiaListPolynomial, imiaListEval, ih]
      ring

/-- Integer-valued functions determine a polynomial over the infinite domain ℤ. -/
theorem polynomial_ext_of_integer_eval {p q : Polynomial ℤ}
    (h : ∀ x : ℤ, p.eval x = q.eval x) : p = q := by
  exact Polynomial.funext h

/-- Reflection: pointwise equality of translated list semantics yields equality
of the corresponding polynomial objects. This deliberately concludes equality
in Polynomial ℤ, not syntactic equality of arbitrary unnormalized lists. -/
theorem imia_list_translation_reflects (a b : List ℤ)
    (h : ∀ x : ℤ, imiaListEval a x = imiaListEval b x) :
    imiaListPolynomial a = imiaListPolynomial b := by
  apply polynomial_ext_of_integer_eval
  intro x
  rw [eval_imiaListPolynomial, eval_imiaListPolynomial]
  exact h x

/-- Full semantic equivalence for polynomial objects over ℤ:
object equality iff their evaluations agree at every integer. -/
theorem integer_polynomial_semantic_equivalence
    (p q : Polynomial ℤ) :
    p = q ↔ ∀ x : ℤ, p.eval x = q.eval x := by
  constructor
  · intro h x
    exact congrArg (fun r : Polynomial ℤ => r.eval x) h
  · intro h
    exact polynomial_ext_of_integer_eval h

end IMIA
