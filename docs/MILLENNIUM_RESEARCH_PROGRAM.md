# IMIA Ω — Millennium Research Program

## Purpose and boundary

This program adds a reproducible research-management layer for the six problems in the Clay Mathematics Institute's Millennium Prize Problems collection other than the Poincaré Conjecture. It is an investigation framework, not a claim that IMIA has solved any of these problems.

**Status discipline:** re-check the current Clay Mathematics Institute problem pages and proposed proof claims before each campaign. Public announcements, preprints, computational evidence, and formalized fragments are not equivalent to a community-accepted solution or a Clay Prize award.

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

The canonical registry is `src/imia/millennium.py`. Each track records its target, proof obligations, computational support, formal-verification boundary, and common acceptance criteria.

## Shared research pipeline

1. Freeze the exact official statement, hypotheses, domain, and date checked.
2. Represent definitions, assumptions, lemmas, dependencies, quantifiers, and target propositions.
3. Attach theorem citations, source versions, proof dependencies, and limitations.
4. Use TGA to separate missing definitions, lemmas, estimates, assumptions, and computational-only observations.
5. Generate falsifiable subgoals with prerequisites, proof strategy, counterexamples, and tests.
6. Explore with exact arithmetic, symbolic algebra, interval arithmetic, numerical experiments, SAT/SMT, or domain solvers as appropriate. Record search bounds.
7. Prove the general quantified statement; tested instances and restricted models are not substitutes.
8. Formalize in Lean 4/Mathlib or another suitable proof assistant. Record toolchain, libraries, axioms, admitted goals, and build output.
9. Conduct independent adversarial review and reproduce proof artifacts.
10. Govern claim state through TECT-X; reopening an upstream lemma must invalidate dependent claims.

## Claim-state policy

Use the existing evidence and TECT-X infrastructure:

`PROPOSED → UNDER REVIEW → SUPPORTED → REPRODUCED`

Also retain `REJECTED`, `INCONCLUSIVE`, and `FURTHER TESTING`. A software test passing does not verify a theorem. A proof checker verifies an encoded proposition relative to its kernel, axioms, and imports; human review must establish that the encoding matches the intended problem.

## Formal verification policy

- No `sorry`, admitted theorem, undocumented axiom, or placeholder may count as a completed proof.
- Pin Lean, Mathlib, and dependencies.
- Export the exact theorem statement and imported axioms/dependencies.
- Preserve proof artifact, build transcript, commit SHA, and independent review.
- Treat formalized special cases as special cases, never silently generalize them.

## Problem-specific cautions

- **Riemann Hypothesis:** finite zero computations cannot establish a statement about every nontrivial zero. Track analytic continuation, functional equation, zero-free regions, and the global claim separately.
- **Navier–Stokes:** numerical simulations do not prove global regularity or finite-time blow-up. Freeze the exact domain, forcing, and initial-data class.
- **Yang–Mills:** lattice and perturbative calculations are not a construction of the required continuum theory. Track gauge group, axioms, continuum limit, nontriviality, and spectral gap.
- **Hodge:** do not conflate rational Hodge classes with integral Hodge classes or stronger variants.
- **Birch and Swinnerton-Dyer:** distinguish rank versus analytic order of vanishing from the full leading-coefficient formula.
- **P versus NP:** fix the computational model. Restricted circuit lower bounds and finite SAT experiments do not settle the general question.

## Implementation status

Implemented: six-track registry, machine-readable non-certifying research plans, and tests for completeness, required metadata, unknown IDs, and no-solution-claim invariant.

Deferred: Lean/Mathlib project and CI, problem-specific formal libraries, literature ingestion, external theorem-prover execution, and independent expert review.

## Next milestones

1. Pin Lean 4 and Mathlib and add a CI job compiling a proof-only starter project.
2. Add typed theorem/assumption/dependency records with upstream invalidation.
3. Select one formalization pilot after reviewing official status and existing formal literature.
4. Add domain-specific computational adapters with boundedness and reproducibility metadata.
5. Require external mathematical review before promoting major claims.
