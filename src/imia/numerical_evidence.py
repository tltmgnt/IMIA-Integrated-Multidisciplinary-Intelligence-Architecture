"""Fail-closed numerical error bounds and refinement diagnostics."""
from __future__ import annotations
import math
from typing import Iterable


def dirichlet_eta_zeta_tail_bound(s: complex, n: int) -> dict[str, object]:
    """Return an eta-to-zeta absolute-tail bound only when Re(s)>1.

    For sigma>1, sum(k=n+1..inf) k^-sigma is at most
    integral(n..inf) x^-sigma dx. Dividing by |1-2**(1-s)|
    transfers this bound through zeta(s)=eta(s)/(1-2**(1-s)).
    """
    if not isinstance(n, int) or isinstance(n, bool) or n < 1:
        raise ValueError("n must be a positive integer")
    s = complex(s)
    if not (math.isfinite(s.real) and math.isfinite(s.imag)):
        raise ValueError("s must have finite real and imaginary parts")
    sigma = s.real
    if sigma <= 1.0:
        return {"status": "UNAVAILABLE_HYPOTHESES_NOT_MET", "bound": None,
                "domain": "Re(s) > 1",
                "reason": "Absolute Dirichlet-series tail bound requires Re(s) > 1.", "n": n}
    denominator = abs(1.0 - 2.0 ** (1.0 - s))
    if denominator == 0.0 or not math.isfinite(denominator):
        return {"status": "UNAVAILABLE_NUMERICAL_DENOMINATOR", "bound": None,
                "domain": "Re(s) > 1",
                "reason": "The eta-to-zeta denominator is not numerically usable.", "n": n}
    bound = (n ** (1.0 - sigma) / (sigma - 1.0)) / denominator
    if not math.isfinite(bound):
        return {"status": "UNAVAILABLE_NUMERICAL_OVERFLOW", "bound": None,
                "domain": "Re(s) > 1",
                "reason": "The computed bound is not finite in binary floating point.", "n": n}
    return {"status": "ANALYTIC_BOUND_FORMULA_APPLICABLE", "bound": bound,
            "domain": "Re(s) > 1",
            "bound_kind": "integral-test upper bound, evaluated in binary64",
            "n": n, "sigma": sigma, "denominator_abs": denominator,
            "caveat": "The formula is analytic; this floating-point evaluation is not an interval-certified bound."}


def refinement_diagnostics(values: Iterable[float]) -> dict[str, object]:
    """Summarize finite-resolution values without inferring convergence."""
    sequence = [float(value) for value in values]
    if len(sequence) < 2:
        raise ValueError("at least two refinement values are required")
    if not all(math.isfinite(value) for value in sequence):
        raise ValueError("all refinement values must be finite")
    differences = [abs(sequence[i + 1] - sequence[i]) for i in range(len(sequence) - 1)]
    ratios = [(differences[i - 1] / differences[i] if differences[i] > 0.0 else None)
              for i in range(1, len(differences))]
    return {"status": "DIAGNOSTIC_ONLY", "values": sequence,
            "successive_absolute_differences": differences,
            "successive_difference_ratios": ratios, "convergence_claim": False,
            "error_bound": None,
            "reason": "Finite refinement comparisons are empirical diagnostics; without a proved scheme-specific stability/consistency theorem and applicable hypotheses, they are not an error bound."}
