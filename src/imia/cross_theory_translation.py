"""Explicit coefficient-list to integer-function semantic translation.

This is a one-way preservation theorem for equal coefficient lists. It does
not prove representation injectivity or arbitrary cross-theory equivalence.
"""
from imia.identity_certificate import check
from imia.bounded_discovery import digest


def translate(certificate):
    if check(certificate)["status"] != "VERIFIED_IDENTITY":
        raise ValueError("verified coefficient identity required")
    p = certificate["payload"]
    a, b = p["lhs"], p["rhs"]
    if max(len(a), len(b)) > 256 or any(abs(x) > 10**9 for x in a + b):
        raise ValueError("translation budget exceeded")

    def literal(xs):
        return "[" + ", ".join(str(x) if x >= 0 else "(" + str(x) + ")" for x in xs) + "]"

    source = """-- Cross-representation semantics: coefficient lists -> integer functions.
def imiaEval : List Int → Int → Int
  | [], _ => 0
  | a :: rest, x => imiaEval rest x * x + a

def imiaPolynomialFunction (cs : List Int) : Int → Int :=
  fun x => imiaEval cs x

theorem imia_translation_preserves_equality
    (a b : List Int) (h : a = b) :
    imiaPolynomialFunction a = imiaPolynomialFunction b := by
  exact congrArg imiaPolynomialFunction h

theorem imia_translation_pointwise
    (a b : List Int) (h : a = b) :
    ∀ x : Int, imiaPolynomialFunction a x = imiaPolynomialFunction b x := by
  intro x
  exact congrArg (fun cs => imiaEval cs x) h

"""
    source += ("theorem imia_certificate_translation :\n"
               "    imiaPolynomialFunction " + literal(a) +
               " = imiaPolynomialFunction " + literal(b) + " := by\n"
               "  apply imia_translation_preserves_equality\n"
               "  decide\n")
    payload = {
        "schema": "imia.cross-theory-translation.v1",
        "certificate_sha256": certificate["sha256"],
        "source_theory": "finite ascending coefficient lists over Int",
        "target_theory": "integer-valued functions Int -> Int",
        "translation": "cs maps to fun x => HornerEval(cs,x)",
        "preservation": "equal source lists imply equal target functions",
        "scope": "one_way_semantic_preservation_for_exact_coefficient_equality",
        "reflection_proved": False,
        "source": source,
    }
    return {"payload": payload, "sha256": digest(payload),
            "formal_status": "PENDING_EXTERNAL_CHECK",
            "millennium_solution": False}


def replay(certificate, artifact):
    try:
        return artifact == translate(certificate)
    except (ValueError, TypeError, KeyError):
        return False
