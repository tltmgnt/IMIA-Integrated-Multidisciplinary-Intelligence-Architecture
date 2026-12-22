"""Exact rational finite checks for zeta at positive integers > 1."""
from fractions import Fraction


def series_bound(k: int, n: int) -> dict:
    """Enclose zeta(k) by a partial sum and integral tail bounds."""
    if type(k) is not int or k < 2 or type(n) is not int or n < 1:
        raise ValueError("require integer k >= 2 and n >= 1")
    if k > 100 or n > 1000:
        raise ValueError("research computation limit exceeded")
    partial = sum((Fraction(1, j**k) for j in range(1, n + 1)), Fraction())
    lower_tail = Fraction(1, (k - 1) * (n + 1)**(k - 1))
    upper_tail = Fraction(1, (k - 1) * n**(k - 1))
    return {"k": k, "n": n, "partial": str(partial),
            "lower": str(partial + lower_tail),
            "upper": str(partial + upper_tail),
            "width": str(upper_tail - lower_tail)}


def research_report():
    return {"schema": "imia.rh.series-research.v1",
            "problem": "Riemann Hypothesis",
            "source": "https://www.claymath.org/wp-content/uploads/2022/05/riemann.pdf",
            "source_locator": "E. Bombieri, I. The problem, definition of zeta",
            "scope": "real integers k >= 2; not the critical strip",
            "result_type": "KNOWN_ELEMENTARY_BOUND",
            "derivation": "For decreasing x^(-k), integral_(n+1)^infty <= tail <= integral_n^infty.",
            "examples": [series_bound(k, n) for k in (2, 3, 4) for n in (1, 5, 10)],
            "unresolved": ["Extend beyond the absolutely convergent series region.",
                           "Establish the location of all nontrivial zeros."],
            "proof_validity": "NOT_ASSESSED", "rh_status": "NOT_ESTABLISHED"}
