"""Bounded univariate integer polynomial identity discovery.

This is a restricted research demonstrator, not a Millennium problem solver.
Coefficients are in ascending degree order. No external prover is invoked.
"""
from itertools import product
import hashlib
import json
import sqlite3


def normalize(p):
    p = tuple(p)
    if not p or any(type(x) is not int for x in p):
        raise ValueError("nonempty integer coefficient sequence required")
    while len(p) > 1 and p[-1] == 0:
        p = p[:-1]
    return p


def digest(value):
    raw = json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(raw.encode()).hexdigest()


def evaluate(p, x):
    return sum(c * x**i for i, c in enumerate(p))


def generate(lhs, degree=2, bound=3):
    """Enumerate possible RHS polynomials in a finite coefficient box."""
    lhs = normalize(lhs)
    if type(degree) is not int or type(bound) is not int or not 0 <= degree <= 5 or not 0 <= bound <= 10:
        raise ValueError("search bounds exceeded")
    if (2 * bound + 1) ** (degree + 1) > 100000:
        raise ValueError("search budget exceeded")
    return [normalize(p) for p in product(range(-bound, bound + 1), repeat=degree + 1)]


def challenge(lhs, rhs, points):
    """Return a counterexample if found; passing samples is not proof."""
    for x in points:
        if type(x) is not int:
            raise ValueError("integer sample required")
        a, b = evaluate(lhs, x), evaluate(rhs, x)
        if a != b:
            return {"x": x, "lhs": a, "rhs": b}
    return None


def verify_identity(lhs, rhs):
    """Exact coefficient comparison proves equality in Z[x] only."""
    a, b = normalize(lhs), normalize(rhs)
    return {"method": "integer_coefficient_comparison",
            "valid": a == b, "scope": "Z[x]",
            "lhs": list(a), "rhs": list(b)}


def discover(lhs, degree=2, bound=3, points=(-2, -1, 0, 1, 2)):
    """Compare two search strategies; return ranked verified candidates."""
    lhs = normalize(lhs)
    points = tuple(points)
    candidates = generate(lhs, degree, bound)
    ranked = []
    for rhs in candidates:
        witness = challenge(lhs, rhs, points)
        if witness is not None:
            continue
        proof = verify_identity(lhs, rhs)
        ranked.append({"rhs": list(rhs), "verification": proof,
                       "status": "VERIFIED_IDENTITY" if proof["valid"] else "UNRESOLVED"})
    ranked.sort(key=lambda x: (not x["verification"]["valid"], len(x["rhs"]), x["rhs"]))
    return {"lhs": list(lhs), "candidate_count": len(candidates),
            "sample_survivors": ranked, "scope": "Z[x]",
            "strategy": "bounded_enumeration"}


def repair(lhs, rhs):
    """Exact coefficient correction, not a general proof-repair algorithm."""
    a, b = normalize(lhs), normalize(rhs)
    n = max(len(a), len(b))
    delta = [((a[i] if i < len(a) else 0) - (b[i] if i < len(b) else 0))
             for i in range(n)]
    fixed = normalize([(b[i] if i < len(b) else 0) + delta[i] for i in range(n)])
    return {"correction": delta, "rhs": list(fixed),
            "verification": verify_identity(a, fixed)}


class ReviewRegistry:
    """SQLite append-only review history through this API, not tamper-proof."""
    def __init__(self, path):
        self.db = sqlite3.connect(path)
        self.db.execute("CREATE TABLE IF NOT EXISTS reviews (id INTEGER PRIMARY KEY, candidate TEXT NOT NULL, record TEXT NOT NULL)")
        self.db.commit()

    def append(self, candidate, review):
        from imia.proof_review import review_applies, record_review
        # Revalidate fields; a digest match alone does not validate a review.
        if not review_applies(candidate, review):
            raise ValueError("stale or mismatched review")
        checked = record_review(candidate, reviewer=review["reviewer"],
                                author=review["author"], decision=review["decision"],
                                rationale=review["rationale"], objections=review["objections"],
                                evidence=review["evidence"])
        self.db.execute("INSERT INTO reviews(candidate,record) VALUES (?,?)",
                        (candidate["sha256"], json.dumps(checked, sort_keys=True)))
        self.db.commit()
        return checked

    def history(self, candidate):
        from imia.proof_handoff import verify_package
        if not verify_package(candidate)["matches"]:
            raise ValueError("invalid candidate")
        return [json.loads(row[0]) for row in self.db.execute(
            "SELECT record FROM reviews WHERE candidate=? ORDER BY id", (candidate["sha256"],))]

    def state(self, candidate):
        history = self.history(candidate)
        return history[-1]["decision"] if history else "UNREVIEWED"

    def close(self):
        self.db.close()


def benchmark():
    """Reproducible small examples, not a Millennium benchmark."""
    cases = [([1, 2, 1], [1, 2, 1]), ([0, 1], [0, 0]),
             ([0, -1, 0, 1], [0, 0])]
    results = []
    for lhs, rhs in cases:
        witness = challenge(lhs, rhs, (-2, -1, 0, 1, 2))
        proof = verify_identity(lhs, rhs)
        results.append({"lhs": lhs, "rhs": rhs, "witness": witness,
                        "verification": proof})
    return {"cases": results, "sha256": digest(results),
            "scope": "finite benchmark of Z[x] identities"}


if __name__ == "__main__":
    print(json.dumps(benchmark(), indent=2, sort_keys=True))
