# Bounded Six-Campaign Lean Certificates

## Purpose

This increment begins mathematical assurance with a narrow, machine-checkable
layer: exact arithmetic statements about the finite outputs recorded in cycle
`a440b176e483446e8ecbcdcb9febcbd9`.

The Lean source is
`formal/lean/IMIA/BoundedCampaignCertificates.lean`. The Real Lean CI workflow
now explicitly builds `IMIA.BoundedCampaignCertificates` using the pinned
Lean/Mathlib toolchain.

## Scope of the six certificates

| Campaign | Formalized bounded statement | Explicitly not established |
|---|---|---|
| Riemann | The two recorded decimal truncation diagnostics are positive and below 1/100. | No rigorous analytic error bound, zero-free region, or Riemann Hypothesis result. |
| Navier–Stokes | The recorded rationalized energy-after value is below energy-before; the recorded divergence residual is below 10^-16. | No correctness proof of the floating-point solver, global regularity, or smoothness. |
| Yang–Mills | The recorded action decimal is nonnegative and the recorded unitarity residual is zero. | No continuum limit, quantum field construction, or mass gap. |
| Hodge | The recorded rational pair is the exact linear combination of the two declared basis vectors in Q^2. | No general Hodge conjecture result, cycle-class theorem, or target-variety generalization. |
| BSD | The seven recorded integer coefficients satisfy the integer Hasse inequalities for the seven tested primes. | No rank equality, analytic continuation, leading-term formula, or BSD conjecture result. |
| P vs NP | The all-false assignment satisfies the bounded cyclic 3-CNF family; Boolean assignment count is 2^n. | No SAT algorithm complexity result, lower bound, or P versus NP separation. |

## Evidence boundary

These Lean theorems prove exact consequences of rational/integer constants
transcribed from the archived JSON output. They do not prove that the original
numerical programs computed those constants correctly. The decimal transcription
must be compared to the digest-bound cycle artifact, and the experiment itself
still needs a genuinely independent implementation and execution.

The Lean kernel checks the theorem proofs under the pinned imported environment.
A passing build is not a proof that these bounded statements imply any open
Millennium target. Statement-fidelity review, dependency/axiom review, and
independent mathematical review remain required.

## Required next gates

1. Pass the new Real Lean build in GitHub Actions.
2. Independently verify the decimal transcriptions against the cycle artifact.
3. Add separately authored reference implementations and authenticated
   independent-execution receipts for all six models.
4. Add target-specific analytic/numerical error and fidelity arguments.
5. Formalize stronger domain lemmas only after exact definitions and assumptions
   have been source-reviewed.
6. Obtain independent expert review and record accept/reject/revise decisions.
7. Re-run the six-campaign assurance gate; do not auto-promote any claim.

## Current disposition

This increment adds bounded formal certificates and a CI build gate. It does not
supply independent reproduction or expert review. The six Millennium campaigns
therefore remain `BLOCKED` for theorem-level assurance.
