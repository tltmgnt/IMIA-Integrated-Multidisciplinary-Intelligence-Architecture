# Campaign 1 — Riemann Hypothesis

Status: FORMALLY VERIFIED PUBLIC PROOF CLAIM; HUMAN EXPOSITION ONGOING  
Target: Every nontrivial zero of the meromorphic continuation of zeta(s) has real part 1/2.

## Exact target

The official statement defines zeta(s) by its Dirichlet series for real part greater than one, extends it meromorphically to the complex plane, and asks that every nontrivial zero lie on the critical line. Finite zero verification is not the target.

Primary statement: https://www.claymath.org/wp-content/uploads/2022/05/riemann.pdf

## New public proof claim and current evidence

Levent Alpöge announced an RH and Dirichlet-GRH Lean development in November 2026. The Lean/Mathlib community issued a joint statement reporting exact statement comparison, successful compilation, kernel verification, and additional proof-checker runs. A shorter Lean development was subsequently released.

Sources:
- https://leanprover-community.github.io/blog/2026/11/21/lean-verification-of-the-riemann-hypothesis/
- https://github.com/lsernau/grh-lean
- https://github.com/mrubinst/grh-lean-verification
- https://www.math.uwaterloo.ca/~mrubinst/alpoge_claude_grh/

The expository reconstruction is not complete: the working guide describes reductions to a main inequality and numbered hypotheses whose proof is delegated to the formal development. A separate non-peer-reviewed preprint disputes the mathematical interpretation of the formal derivation. That objection is a review target, not an established refutation.

Objection source: https://www.preprints.org/manuscript/202611.2463

## Distinct research routes

1. Analytic and explicit-formula route: derive zero constraints from prime-power sums, explicit formulae, and sharp error terms. The main challenge is positivity or cancellation strong enough for every zero.
2. Equivalent-criterion route: Li coefficients, Weil criteria, Nyman–Beurling-type criteria, and prime-counting error formulations. The main challenge is proving all-index inequalities, not finite initial segments.
3. Spectral/operator route: construct a self-adjoint operator whose spectrum encodes zero ordinates, and prove the exact trace/determinant identity.
4. Arithmetic/geometric route: compare classical zeta with zeta functions over finite fields, where cohomological spectral methods prove analogues; identify a valid characteristic-zero bridge.
5. Formal-proof reconstruction: independently reconstruct the Lean dependency graph and the analytic meaning of its decisive inequalities.

## Proof obligations and attacks

- Freeze the exact Mathlib RH proposition and compare it with Bombieri's official formulation.
- Pin the compact proof commit, Lean version, Mathlib commit, imports, axioms, and theorem dependencies.
- Reproduce the formal build and kernel checks independently from a clean environment.
- Reconstruct the main analytic inequality in ordinary mathematical prose and prove each numbered hypothesis independently.
- Check analytic continuation, zero/reflection, summation, limiting, and positivity arguments.
- Evaluate the foundational critique line by line; distinguish ordinary reliance on foundational axioms from genuine circularity or a hidden stronger premise.
- Check the claimed Dirichlet-L-function generalizations against their character hypotheses.

## Assurance

External formal-verification reports are substantial evidence about the Lean artifact. IMIA has not yet independently reproduced the proof or completed a human mathematical reconstruction. The campaign remains UNDER REVIEW.


## Updated external proof audit — 25 December 2026

**Disposition: FORMALLY VERIFIED PUBLIC PROOF CLAIM; HUMAN EXPOSITION STILL DEVELOPING.**

The public Lean repository `lsernau/grh-lean` is pinned at commit `72fead102f663d5c7a407964a13dc0cf9d977207`. Its compact edition states Mathlib's `RiemannHypothesis` theorem and four additional zeta/Dirichlet L-function consequences. The README reports no `sorry`, only standard Lean axioms, and a successful kernel replay. The Lean FRO / Mathlib Initiative published a formal verification statement; Waterloo's independent report says 794 compact modules compiled and six checking modes passed against the reference statements.

Sources:
- https://github.com/lsernau/grh-lean/tree/72fead102f663d5c7a407964a13dc0cf9d977207
- https://leanprover-community.github.io/blog/posts/riemann-hypothesis/
- https://www.math.uwaterloo.ca/~mrubinst/alpoge_claude_grh/
- https://www.claymath.org/year_type/2026/

The remaining issue is no longer merely a search for an RH proof: a formal proof claim with strong independent machine assurance exists. Human-readable reconstruction, specialist understanding, and the CMI process remain active. IMIA has not independently rebuilt/replayed the external repository in this cycle. The completed-ξ symmetry note remains a valid auxiliary theorem, but is no longer a description of the leading research frontier.
