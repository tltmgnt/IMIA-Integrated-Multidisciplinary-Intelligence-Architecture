"""Export coefficient equality obligations; never infer Lean success from export."""
from imia.identity_certificate import check
from imia.bounded_discovery import digest


def export(certificate):
    """Produce a closed Lean theorem for the exact certificate's coefficients."""
    result = check(certificate)
    if result["status"] != "VERIFIED_IDENTITY":
        raise ValueError("a verified identity certificate is required")
    p = certificate["payload"]
    a, b = p["lhs"], p["rhs"]
    if max(len(a), len(b)) > 256 or any(abs(x) > 10**9 for x in a + b):
        raise ValueError("Lean export budget exceeded")
    def literal(xs):
        return "[" + ", ".join(str(x) if x >= 0 else "(" + str(x) + ")" for x in xs) + "]"
    source = ("-- Generated coefficient equality; no external axioms.\n"
              "theorem imia_identity : (" + literal(a) + " : List Int) = " +
              literal(b) + " := by decide\n")
    payload = {"schema": "imia.lean-obligation.v1",
               "certificate_sha256": certificate["sha256"],
               "scope": "coefficient_list_equality",
               "source": source}
    return {"payload": payload, "sha256": digest(payload),
            "formal_status": "PENDING_EXTERNAL_CHECK",
            "millennium_solution": False}


def validate_export(certificate, artifact):
    """Check exact regeneration, not external proof acceptance."""
    try:
        return artifact == export(certificate)
    except (ValueError, TypeError, KeyError):
        return False


if __name__ == "__main__":
    from imia.identity_certificate import construct
    print(export(construct([1, 2, 1], [1, 2, 1]))["payload"]["source"], end="")
