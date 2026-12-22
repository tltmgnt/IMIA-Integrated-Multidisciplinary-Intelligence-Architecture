"""Export a universal integer evaluation theorem for an exact certificate.

Export is not proof acceptance. The generated source must be checked by Lean.
"""
from imia.identity_certificate import check
from imia.bounded_discovery import digest


def export(certificate):
    if check(certificate)["status"] != "VERIFIED_IDENTITY":
        raise ValueError("verified identity certificate required")
    p = certificate["payload"]
    a, b = p["lhs"], p["rhs"]
    if max(len(a), len(b)) > 256 or any(abs(x) > 10**9 for x in a + b):
        raise ValueError("Lean export budget exceeded")

    def literal(xs):
        return "[" + ", ".join(str(x) if x >= 0 else "(" + str(x) + ")" for x in xs) + "]"

    source = """-- Integer Horner evaluation; coefficients in ascending order.
def imiaEval : List Int → Int → Int
  | [], _ => 0
  | a :: rest, x => imiaEval rest x * x + a

theorem imia_eval_congr (a b : List Int) (h : a = b) :
    ∀ x : Int, imiaEval a x = imiaEval b x := by
  intro x
  exact congrArg (fun cs => imiaEval cs x) h

"""
    source += ("theorem imia_polynomial_identity :\n"
               "    ∀ x : Int, imiaEval " + literal(a) +
               " x = imiaEval " + literal(b) + " x := by\n"
               "  exact imia_eval_congr _ _ (by decide)\n")
    payload = {"schema": "imia.lean-generalization.v1",
               "certificate_sha256": certificate["sha256"],
               "scope": "integer_horner_evaluation_all_integers",
               "source": source}
    return {"payload": payload, "sha256": digest(payload),
            "formal_status": "PENDING_EXTERNAL_CHECK",
            "millennium_solution": False}


def validate_export(certificate, artifact):
    try:
        return artifact == export(certificate)
    except (ValueError, TypeError, KeyError):
        return False


if __name__ == "__main__":
    from imia.identity_certificate import construct
    print(export(construct([1, 2, 1], [1, 2, 1]))["payload"]["source"], end="")
