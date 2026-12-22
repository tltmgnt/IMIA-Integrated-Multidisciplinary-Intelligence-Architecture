import IMIA.FiniteListPolynomialBridge

namespace IMIA

/-- A polynomial over an integral domain is determined by its values on a
finite set whose cardinality exceeds the maximum of the two natural degrees.
The cardinality and evaluation premises are explicit: finite samples alone
are not sufficient without this degree bound. -/
theorem polynomial_eq_of_finite_eval_on_finset
    {p q : Polynomial ℤ} (points : Finset ℤ)
    (heval : ∀ x ∈ points, p.eval x = q.eval x)
    (hcard : max p.natDegree q.natDegree < points.card) :
    p = q := by
  exact Polynomial.eq_of_natDegree_lt_card_of_eval_eq' p q points heval hcard

/-- The same identity theorem stated using an explicit natural degree bound. -/
theorem polynomial_eq_of_finite_eval_with_degree_bound
    {p q : Polynomial ℤ} (points : Finset ℤ) (degreeBound : ℕ)
    (hp : p.natDegree ≤ degreeBound)
    (hq : q.natDegree ≤ degreeBound)
    (heval : ∀ x ∈ points, p.eval x = q.eval x)
    (hcard : degreeBound < points.card) :
    p = q := by
  apply polynomial_eq_of_finite_eval_on_finset points heval
  exact max_lt_iff.mpr ⟨lt_of_le_of_lt hp hcard, lt_of_le_of_lt hq hcard⟩

end IMIA
