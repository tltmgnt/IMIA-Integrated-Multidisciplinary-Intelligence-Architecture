"""End-to-end bounded identity experiment with reproducible evidence."""
from imia.bounded_discovery import (normalize, generate, challenge, verify_identity,
                                    repair, digest)


def run(lhs, *, degree=2, bound=2, points=(-2, -1, 0, 1, 2)):
    """Search two strategies, challenge, repair and exactly check Z[x] identities.

    Enumeration is intentionally capped; this is not general proof search.
    """
    lhs = normalize(lhs)
    if type(degree) is not int or type(bound) is not int:
        raise ValueError("integer search bounds required")
    if not 0 <= degree <= 5 or not 0 <= bound <= 10:
        raise ValueError("invalid search bounds")
    if (2 * bound + 1) ** (degree + 1) > 100000:
        raise ValueError("search budget exceeded")
    points = tuple(points)
    if not points or any(type(x) is not int for x in points):
        raise ValueError("nonempty integer sample required")
    candidates = generate(lhs, degree, bound)
    # Strategy A: sample screening. Strategy B: exact coefficient comparison.
    sampled = [p for p in candidates if challenge(lhs, p, points) is None]
    exact = [p for p in candidates if verify_identity(lhs, p)["valid"]]
    ranked = sorted(sampled, key=lambda p: (not verify_identity(lhs, p)["valid"], len(p), p))
    records = []
    for p in ranked:
        records.append({"candidate": list(p), "verification": verify_identity(lhs, p)})
    result = {"schema": "imia.bounded-discovery.v1", "scope": "Z[x]",
              "lhs": list(lhs), "points": list(points), "degree": degree, "bound": bound,
              "candidate_count": len(candidates), "sample_survivors": records,
              "exact_matches": [list(p) for p in exact],
              "status": "VERIFIED_IDENTITY" if exact else "UNRESOLVED",
              "proof_method": "integer_coefficient_comparison",
              "millennium_solution": False}
    return {"payload": result, "sha256": digest(result)}


def replay(report):
    """Recompute from inputs; a matching digest alone is not verification."""
    p = report["payload"]
    if report.get("sha256") != digest(p):
        return False
    return run(p["lhs"], degree=p["degree"], bound=p["bound"],
               points=p["points"]) == report


def repair_candidate(lhs, rhs, points=(-2, -1, 0, 1, 2)):
    """Return a witness and exact coefficient correction for a candidate."""
    lhs, rhs = normalize(lhs), normalize(rhs)
    return {"witness": challenge(lhs, rhs, points),
            "before": verify_identity(lhs, rhs), "repair": repair(lhs, rhs)}


if __name__ == "__main__":
    import json
    print(json.dumps(run([1, 2, 1]), indent=2, sort_keys=True))
