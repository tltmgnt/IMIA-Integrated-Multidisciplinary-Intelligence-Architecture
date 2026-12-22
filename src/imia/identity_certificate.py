"""Small exact polynomial identity certificate kernel over Z[x].

Certificates establish coefficient equality only, not arbitrary theorem proofs.
"""
from imia.bounded_discovery import normalize, digest


def construct(lhs, rhs):
    """Build an explicit coefficient equality certificate for review."""
    a, b = normalize(lhs), normalize(rhs)
    n = max(len(a), len(b))
    rows = [[i, a[i] if i < len(a) else 0,
             b[i] if i < len(b) else 0] for i in range(n)]
    payload = {"schema": "imia.identity-certificate.v1", "scope": "Z[x]",
               "lhs": list(a), "rhs": list(b), "rows": rows}
    return {"payload": payload, "sha256": digest(payload)}


def check(certificate):
    """Reconstruct all rows and verify equality; never trust a digest alone."""
    try:
        p = certificate["payload"]
        if certificate != construct(p["lhs"], p["rhs"]):
            return {"status": "INVALID", "reason": "certificate mismatch"}
        for i, a, b in p["rows"]:
            if a != b:
                return {"status": "REJECTED", "witness": {
                    "coefficient": i, "lhs": a, "rhs": b}}
        return {"status": "VERIFIED_IDENTITY", "scope": "Z[x]",
                "certificate_sha256": certificate["sha256"],
                "millennium_solution": False}
    except (KeyError, TypeError, ValueError, IndexError):
        return {"status": "INVALID", "reason": "malformed certificate"}


def from_discovery(report, candidate):
    """Bind a checked certificate to a replayed discovery report."""
    from imia.discovery_workflow import replay
    if not replay(report):
        raise ValueError("discovery report failed replay")
    p = report["payload"]
    if list(normalize(candidate)) not in p["exact_matches"]:
        raise ValueError("candidate is not an exact match in this report")
    certificate = construct(p["lhs"], candidate)
    result = check(certificate)
    if result["status"] != "VERIFIED_IDENTITY":
        raise ValueError("certificate failed verification")
    return {"discovery_sha256": report["sha256"], "certificate": certificate,
            "verification": result, "review_state": "PENDING",
            "millennium_solution": False}
