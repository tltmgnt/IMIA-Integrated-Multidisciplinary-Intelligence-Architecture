# IMIA Ω — Millennium Research Program

## Purpose and boundary

This program adds a reproducible research-management layer for the six problems in
the Clay Mathematics Institute's Millennium Prize Problems collection other than
the Poincaré Conjecture. It is an investigation framework, not a claim that IMIA
has solved any of these problems.

**Status discipline:** re-check the current Clay Mathematics Institute problem
pages and any proposed proof claims before starting or updating a campaign. Public
announcements, preprints, computational evidence, and formalized fragments are not
equivalent to a community-accepted solution or a Clay Prize award.

Official starting point: https://www.claymath.org/millennium-problems/

## Six research tracks

| Stable ID | Problem | Primary discipline |
|---|---|---|
| `riemann-hypothesis` | Riemann Hypothesis | Analytic number theory |
| `navier-stokes` | Navier–Stokes Existence and Smoothness | Nonlinear PDE |
| `yang-mills-mass-gap` | Yang–Mills Existence and Mass Gap | Mathematical physics |
| `hodge-conjecture` | Hodge Conjecture | Algebraic geometry |
| `birch-swinnerton-dyer` | Birch and Swinnerton-Dyer Conjecture | Arithmetic geometry |
| `p-vs-np` | P versus NP | Computational complexity |

The canonical machine-readable registry is `src/imia/millennium.py`. It records a
target statement, core proof obligations, useful computational experiments,
formal-verification boundaries, and acceptance criteria for each track.

## Shared research pipeline

1. **Freeze the problem statement.** Capture the exact official formulation,
   hypotheses, domain, coefficient field, computational model, and date checked.
2. **Represent the mathematical state.** Build a typed definition graph for objects,
   assumptions, lemmas, dependencies, quantifiers, and target propositions.
3. **Map known mathematics.** Attach theorem citations, source versions, proof
   dependencies, and known limitations. Do not treat generated summaries as sources.
4. **Identify gaps (TGA).** Separate missing definitions, missing lemmas, unresolved
   estimates, unsupported assumptions, and computational-only observations.
5. **Generate testable subgoals.** Each proposed lemma must include a statement,
   prerequisites, a proof strategy, possible counterexamples, and a falsification test.
6. **Explore computationally.** Use exact arithmetic, symbolic algebra, interval
   arithmetic, numerical experiments, SAT/SMT, or domain-specific solvers as
   appropriate. Label every bounded experiment with its search space and limits.
7. **Prove generally.** A proof must cover the full quantified statement, not only
   tested instances, sampled parameters, or a restricted model.
8. **Formalize and check.** Encode definitions and proof steps in Lean 4/Mathlib or
   another suitable proof assistant. Record toolchain, library versions, axioms,
   admitted goals, and build output. An unproved placeholder is not a proof.
9. **Attack and reproduce.** Independent reviewers should inspect assumptions,
   edge cases, dependency chains, and proof artifacts. Preserve reproduction logs.
10. **Govern claim state (TECT-X).** Keep proposals separate from accepted claims;
    reopening an upstream lemma must invalidate dependent claims.

## Claim-state policy

Use the existing IMIA evidence and TECT-X infrastructure. The intended progression is:

`PROPOSED → UNDER REVIEW → SUPPORTED → REPRODUCED`

Also retain `REJECTED`, `INCONCLUSIVE`, and `FURTHER TESTING` outcomes.
A software test passing means the software behaved as tested; it does not verify a
mathematical theorem. A formal proof checker verifies a proof relative to its kernel,
axioms, imported libraries, and encoded statement; it does not establish that the
encoded statement faithfully matches the Clay problem without human review.

## Formal verification policy

- No `sorry`, admitted theorem, untrusted axiom, or placeholder may be counted as a
  completed proof.
- Pin Lean, Mathlib, and other proof-assistant dependencies for each reproducible run.
- Export the exact theorem statement and all imported axioms/dependencies.
- Preserve a proof artifact, build transcript, commit SHA, and independent review.
- Use a second checker or independent formalization for high-impact claims when feasible.
- A formalized special case is recorded as a special case, never generalized silently.

## Problem-specific cautions

### Riemann Hypothesis
Finite zero computations can detect errors in conjectures and support exploration,
but cannot establish a statement about every nontrivial zero. Track analytic
continuation, the functional equation, zero-free regions, and the precise global
claim separately.

### Navier–Stokes
Numerical fluid simulations do not prove global regularity or finite-time blow-up.
Freeze the exact domain, forcing, and initial-data class from the official formulation.
Track every regularity estimate and avoid circular use of the desired conclusion.

### Yang–Mills existence and mass gap
Lattice and perturbative calculations are not a construction of the required
continuum quantum field theory. Track the gauge group, axioms, continuum limit,
nontriviality, and positive spectral gap as separate obligations.

### Hodge Conjecture
Do not conflate rational Hodge classes with integral Hodge classes or stronger
variants. Record smoothness, projectivity, coefficient field, codimension, and
cycle-class map explicitly.

### Birch and Swinnerton-Dyer
Distinguish the equality between algebraic rank and analytic order of vanishing
from the full leading-coefficient formula. State hypotheses and arithmetic
invariants exactly; bounded elliptic-curve databases are experimental evidence only.

### P versus NP
Fix the computational model and reduction conventions. A proof of separation must
cover all polynomial-time algorithms in the stated model; restricted circuit lower
bounds or finite SAT experiments are not a general separation proof.

## Current implementation

- Added a stable six-track registry and machine-readable research-plan function.
- Added tests for registry completeness, required proof metadata, unknown IDs, and
  the invariant that generated plans do not claim a solution.
- Existing IMIA evidence, review, ledger, and dependency-impact facilities remain
  the intended shared assurance layer.
- A pinned Lean/Mathlib starter project and formal-check evidence adapter are now
  implemented. Problem-specific formal libraries, automatic proof execution from
  Python, literature ingestion, and independent expert review remain subsequent
  milestones; no Millennium problem has been formalized by this pilot.

## Next milestones

1. Pin a Lean 4 and Mathlib toolchain and add a CI job that compiles a proof-only
   starter project.
2. Add a typed theorem/assumption/dependency schema with upstream invalidation.
3. Build one problem-specific formalization pilot, selected after checking the
   current official problem status and existing formal literature.
4. Add domain-specific computational experiment adapters with boundedness and
   reproducibility metadata.
5. Require external mathematical review before promoting any major claim.
