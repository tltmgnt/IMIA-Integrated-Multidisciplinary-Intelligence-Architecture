"""Certificate-bound Lean export for polynomial/function semantic equivalence.

The formal target is equality of Polynomial Int objects. Raw coefficient lists
are syntax and are not injective unless normalized (for example, trailing
zero coefficients). No finite sample is treated as a universal premise.
"""
from imia.bounded_discovery import digest

MAX_COEFFICIENTS = 256
MAX_ABS_COEFFICIENT = 10**9


def _validate(coefficients):
    if not isinstance(coefficients, (list, tuple)):
        raise ValueError("coefficient list required")
    if len(coefficients) > MAX_COEFFICIENTS:
        raise ValueError("coefficient count limit exceeded")
    if any(type(value) is not int or abs(value) > MAX_ABS_COEFFICIENT
           for value in coefficients):
        raise ValueError("integer coefficient or magnitude limit violated")
    return list(coefficients)


def _lean_list(coefficients):
    values = [str(value) if value >= 0 else f"({value})"
              for value in coefficients]
    return "[" + ", ".join(values) + "]"


def construct_equivalence(lhs, rhs):
    """Create a replayable artifact containing a universal reflection theorem."""
    a, b = _validate(lhs), _validate(rhs)
    source = """import Mathlib

namespace IMIA.Generated

def imiaListEval : List Int → Int → Int
  | [], _ => 0
  | a :: rest, x => imiaListEval rest x * x + a

noncomputable def imiaListPolynomial : List Int → Polynomial Int
  | [], _ => 0
  | a :: rest => Polynomial.C a + Polynomial.X * imiaListPolynomial rest

theorem eval_imiaListPolynomial (coefficients : List Int) (x : Int) :
    (imiaListPolynomial coefficients).eval x = imiaListEval coefficients x := by
  induction coefficients with
  | nil => simp [imiaListPolynomial, imiaListEval]
  | cons a rest ih =>
      simp [imiaListPolynomial, imiaListEval, ih]
      ring

theorem polynomial_ext_of_integer_eval {p q : Polynomial Int}
    (h : ∀ x : Int, p.eval x = q.eval x) : p = q := by
  exact Polynomial.funext h

theorem imia_list_translation_reflects (a b : List Int)
    (h : ∀ x : Int, imiaListEval a x = imiaListEval b x) :
    imiaListPolynomial a = imiaListPolynomial b := by
  apply polynomial_ext_of_integer_eval
  intro x
  rw [eval_imiaListPolynomial, eval_imiaListPolynomial]
  exact h x

theorem integer_polynomial_semantic_equivalence
    (p q : Polynomial Int) :
    p = q ↔ ∀ x : Int, p.eval x = q.eval x := by
  constructor
  · intro h x
    exact congrArg (fun r : Polynomial Int => r.eval x) h
  · intro h
    exact polynomial_ext_of_integer_eval h

end IMIA.Generated

"""
    source += (
        "theorem imia_certificate_reflection :\n"
        "    (∀ x : Int, IMIA.Generated.imiaListEval " + _lean_list(a) +
        " x = IMIA.Generated.imiaListEval " + _lean_list(b) + " x) →\n"
        "    IMIA.Generated.imiaListPolynomial " + _lean_list(a) +
        " = IMIA.Generated.imiaListPolynomial " + _lean_list(b) + " := by\n"
        "  intro h\n"
        "  exact IMIA.Generated.imia_list_translation_reflects _ _ h\n"
    )
    payload = {
        "schema": "imia.polynomial-representation-equivalence.v1",
        "lhs_coefficients": a,
        "rhs_coefficients": b,
        "source_representation": "Polynomial Int objects interpreted from finite coefficient lists",
        "target_representation": "integer-valued functions on all Int",
        "preservation": "polynomial object equality implies pointwise evaluation equality",
        "reflection": "pointwise equality on every integer implies polynomial object equality",
        "raw_list_injectivity": False,
        "raw_list_caveat": "trailing zero coefficients can encode the same polynomial",
        "formal_status": "PENDING_LEAN_EXECUTION",
        "source": source,
        "millennium_solution": False,
    }
    return {"payload": payload, "sha256": digest(payload)}


def replay(artifact):
    """Rebuild the artifact from its declarations; reject edited source or claims."""
    try:
        p = artifact["payload"]
        expected = construct_equivalence(p["lhs_coefficients"], p["rhs_coefficients"])
        return artifact == expected
    except (KeyError, TypeError, ValueError):
        return False
