# M70 — Numerical error controls and refinement evidence

## Purpose

M70 adds a fail-closed boundary between analytic error bounds and empirical finite-resolution comparisons. It does not claim that any of the six research problems has been solved.

## Dirichlet eta / zeta

For Re(s) = sigma > 1, the absolute tail after n terms satisfies

    |sum from k=n+1 to infinity of (-1)^(k-1) k^(-s)|
      <= sum from k=n+1 to infinity of k^(-sigma)
      <= integral from n to infinity of x^(-sigma) dx
      = n^(1-sigma)/(sigma-1).

Using zeta(s) = eta(s)/(1 - 2^(1-s)) gives the corresponding zeta truncation bound after division by |1 - 2^(1-s)|. The implementation returns this formula only for Re(s)>1.

The current Riemann campaign samples Re(s)=1/2. This bound is therefore unavailable for those samples. The implementation explicitly returns UNAVAILABLE_HYPOTHESES_NOT_MET and does not extrapolate the Re(s)>1 bound to the critical line. The formula is evaluated in binary64 and is not interval-certified arithmetic.

## Navier–Stokes and other refinement studies

refinement_diagnostics records successive absolute differences and ratios for supplied finite-resolution outputs. It always returns DIAGNOSTIC_ONLY, convergence_claim=false, and error_bound=null.

For the current one-step, finite Fourier-Galerkin Navier–Stokes experiment, time-step or mode refinements may be useful diagnostics. They do not by themselves establish convergence to a PDE solution, a validated PDE error bound, global regularity, or singularity formation. A scheme-specific stability and consistency argument with verified hypotheses is still needed.

## Assurance interpretation

- ANALYTIC_BOUND_FORMULA_APPLICABLE: the stated analytic inequality's domain condition is met; the returned floating-point value is not an interval-arithmetic certificate.
- UNAVAILABLE_HYPOTHESES_NOT_MET: no bound is asserted.
- DIAGNOSTIC_ONLY: finite comparisons are reported without promoting them to convergence or error claims.

These utilities do not change campaign claim states, count as independent reproductions, or verify original model implementations. Existing bounded Lean certificates remain certificates only for their encoded finite statements.
