# Navier–Stokes TGA-Ω campaign

This directory contains the IMIA assurance workstream for the three-dimensional
incompressible Navier–Stokes problem. It audits a public forced-breakdown
formalization; it does not claim a new proof.

## Current campaign disposition

**WP-00: source reference frozen; independent reproduction NOT RUN.**  
**WP-01: C/D statement map recorded; semantic equivalence obligations OPEN.**  
**TECT-X: BLOCKED.** No theorem is accepted by IMIA.

The source snapshot is recorded in
[wp00-source-freeze.json](wp00-source-freeze.json). It pins the upstream
`openai/NavierStokesAndEuler` commit, Git tree, selected Git blob identifiers,
Lean toolchain, named C/D declarations, and upstream formalization metadata.
The upstream metadata is self-assessed. Git object identifiers provide
version locators; they are not a substitute for independently checking out
the repository or hashing downloaded bytes.

Validate the structural contract:

```sh
python scripts/validate_navier_stokes_source_freeze.py research/navier-stokes/wp00-source-freeze.json
python scripts/validate_navier_stokes_statement_alignment.py research/navier-stokes/wp01-statement-alignment.json
pytest tests/test_navier_stokes_source_freeze.py tests/test_navier_stokes_statement_alignment.py
```

The validator is intentionally fail-closed. It does not fetch Git objects,
compile Lean, run Comparator, audit PDE estimates, or certify theorem
correctness.

## Scope boundary

- **C:** forced breakdown on Euclidean space.
- **D:** forced breakdown on the periodic torus.
- **A/B:** unforced global regularity/breakdown alternatives remain outside
  this campaign's C/D claim and are not established by the forced construction.

## Work-package roadmap

| Work package | Objective | State |
|---|---|---|
| WP-00 | Freeze source commit, tree, relevant blobs, toolchain, theorem declarations, and evidence boundary | FROZEN REFERENCE; REPRODUCTION NOT RUN |
| WP-01 | Map formal C/D declarations to Clay hypotheses; close derivative/operator/solution-class equivalence obligations | MAPPING RECORDED; EQUIVALENCE REVIEW OPEN |
| WP-02 | Audit core profile and concentrating-vortex definitions/estimates | PENDING |
| WP-03 | Audit annular stress and oscillatory cancellation | PENDING |
| WP-04 | Audit the correction/iteration cycle and convergence obligations | PENDING |
| WP-05 | Audit exterior heat solution and spatial localization | PENDING |
| WP-06 | Audit smooth extension of the forcing/residual through the terminal time | PENDING |
| WP-07 | Audit kinetic-energy bound and velocity-norm blow-up conclusions | PENDING |
| WP-08 | Audit uniqueness/nonexistence implications for alternatives C/D | PENDING |
| WP-09 | Reproduce Lean/Lake build, Comparator challenges, and axiom inventory | PENDING |
| WP-10 | Independent PDE review, adversarial reproduction, and TECT-X decision | PENDING |

WP-01 records a preliminary C/D mapping in [wp01-statement-alignment.md](wp01-statement-alignment.md) and [wp01-statement-alignment.json](wp01-statement-alignment.json). EQ-01 has a derivative norm-comparison audit specification in [wp01-eq01-derivative-audit.json](wp01-eq01-derivative-audit.json), checked by `scripts/validate_navier_stokes_eq01.py` and `tests/test_navier_stokes_eq01.py`. It records the finite-dimensional constants (1 and d^(m/2)) and keeps the closed-half-space boundary case open; it does not contain Lean proofs of those bounds or certify exact formal equivalence. A partial Lean formalization now lives in `formal/lean/IMIA/Research/NavierStokes/EQ01.lean` and is imported by the aggregate `IMIA` library. It proves the operator-norm bound for unit direction tuples for both unrestricted and within-set iterated derivatives. PR #1270 merged at `7c4d149c14ac0d873fb3eeb0b233c03434aa6241`; its repaired head passed all 13 attached workflow runs, including the aggregate `lean-formal-check`. PR #1271 merged at `d434c4e0cacf09920334020cf5c834c95cefedf8`; all 13 attached workflow runs passed, including all nine main-CI jobs and the aggregate `lean-formal-check`. The scalar decay-constant absorption sublemma has exact-head Lean build evidence. EQ-01-L2 now has a written finite-dimensional multilinear-expansion/Cauchy–Schwarz derivation in [eq01-l2-coordinate-to-operator-proof.md](eq01-l2-coordinate-to-operator-proof.md), with constants 3^(m/2) for the initial-velocity domain and 4^(m/2) for the forcing domain. This is mathematical analysis only, not a Lean proof; EQ01-L2 remains unformalized. The first Cauchy–Schwarz factor of EQ01-L2 now has a Lean source lemma, `euclideanSpace_sum_abs_le_sqrt_card_mul_norm`, using Mathlib's finite-sum square bound. This is a partial source addition pending exact-head compilation; the multilinear expansion and operator-norm supremum steps remain to be formalized, so EQ01-L2 is still open. Multi-index correspondence and time-boundary analysis remain open. No later work package is implied complete by these records. Every result
must bind to exact source revisions and separately report tests, formal
compilation, statement fidelity, PDE analysis, and independent reproduction.
