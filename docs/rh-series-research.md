# Riemann zeta series research
Source: E. Bombieri, official Clay problem description, section I:
https://www.claymath.org/wp-content/uploads/2022/05/riemann.pdf

The source defines zeta by a convergent series for Re(s)>1. For integer
k>=2 and N>=1, the integral comparison for decreasing x^(-k) gives

    S_N + (N+1)^(1-k)/(k-1) <= zeta(k) <= S_N + N^(1-k)/(k-1).

This follows by bounding each term of the remaining series with integrals
over adjacent unit intervals. The implementation uses exact rational arithmetic
and reports the interval width. It limits input sizes to bound computation.
These are known elementary estimates, not new results or a proof of RH.
The critical strip requires analytic continuation and substantially different
arguments; this computation does not locate or certify nontrivial zeros.
The source is cited for the definition; the integral bound is derived here.
Run with the package installed: python scripts/build_rh_series_research.py
The report is standalone and is not yet connected to the candidate ledger.
