# Campaign 2 — Navier–Stokes Existence and Smoothness

Status: PUBLIC FORMALIZED C/D CLAIM; IMIA REPLAY AND PDE REVIEW OPEN  
Target: The exact three-dimensional incompressible Navier–Stokes alternatives in Fefferman's official problem description.

Official statement: https://www.claymath.org/wp-content/uploads/2022/06/navierstokes.pdf

## Exact formulation

Fefferman states four alternatives. A and B concern global smooth solutions for arbitrary smooth initial data with no force, on R3 and the periodic torus. C and D concern breakdown for some smooth initial data and smooth force, on those respective domains.

## Public construction claim

OpenAI's September 2026 paper, Finite Time Blowup for Navier–Stokes, Theorem 1.1, claims that for every positive viscosity there is a smooth compactly supported space-time force, zero initial velocity, and a smooth incompressible solution on R3 x [0,1), with compact spatial support at each pre-singular time, uniformly bounded L2 kinetic energy, and L-infinity velocity norm becoming unbounded as t approaches 1. The paper states that this establishes C; compact support yields D.

Sources:
- https://cdn.openai.com/pdf/32d9f210-8b73-45e0-91bc-82a30aef8a9a/navier-stokes.pdf
- https://github.com/openai/NavierStokesAndEuler
- https://openai.com/index/navier-stokes-solution/

This is a forced breakdown result. It does not say that every unforced smooth datum blows up. Compactly supported smooth force/data satisfy stronger decay than Fefferman's rapid-decay hypotheses, subject to verification of the complete construction and statement match.

The Lean repository's formalization metadata reports zero sorry declarations for its named results and only the standard axioms propext, Classical.choice, and Quot.sound. Its review field is self-assessed, so independent PDE review remains necessary.

## Candidate mathematical mechanism

The paper describes a concentrating axisymmetric vortex core, a transition annulus, oscillatory pulses whose quadratic momentum flux cancels the singular residual, higher-order corrections, a heat-equation exterior, and spatial localization. The force is the resulting smooth residual after the cancellation scheme.

## Highest-value proof obligations

1. Reproduce the pinned Lean build, exact challenge statements, comparator checks, and axiom audit.
2. Check equivalence of the formal C/D statements to Fefferman's definitions, including the pressure periodicity erratum.
3. Independently verify the all-order estimates for the core, annular stress, oscillatory realization, corrections, heat exterior, and localization.
4. Verify that the residual force extends smoothly through the singular time and has the required support and decay.
5. Verify the energy bound and divergence of the L-infinity norm.
6. Audit the uniqueness argument that excludes any alternative global smooth solution with the same data.
7. Obtain independent review by PDE specialists.

## Alternative routes retained

- Unforced regularity A/B, using critical spaces, vorticity criteria, and partial regularity.
- Forced breakdown C/D, including the published construction.
- Blow-up obstruction analysis and conditional regularity criteria.
- Weak/strong solution uniqueness and the role of suitable weak solutions.

No route is silently substituted for another. The public claim is a serious candidate for C/D, not yet an IMIA-accepted theorem.


## Updated exact formalization audit — 25 December 2026

**Disposition: FORMALIZED PUBLIC CLAIM FOR FEFFERMAN ALTERNATIVES C AND D; IMIA REPLAY AND PDE SPECIALIST REVIEW OPEN.**

Pinned repository: `openai/NavierStokesAndEuler` commit `f9e8bc5b38b6e212696e8a30e3e91517af887bbd`.

The inspected solution entry point `NavierStokes/ComparatorSolution.lean` exposes:
- `navier_stokes_breakdown_R3` for alternative C;
- `navier_stokes_breakdown_periodic` for alternative D.

The first delegates to `NavierStokesR3.theorem_1_1`; the second delegates to `PeriodicPaper.periodic_corollary`. The repository's `formalization.yaml` reports zero `sorry` declarations for these results and only `propext`, `Classical.choice`, and `Quot.sound`. It labels its review status `self-assessed`. The Comparator reference module is distinct from the solution module; the reference theorem placeholders are not imported into the proof entry point.

Pinned artifacts:
- https://github.com/openai/NavierStokesAndEuler/blob/f9e8bc5b38b6e212696e8a30e3e91517af887bbd/NavierStokes/ComparatorSolution.lean
- https://github.com/openai/NavierStokesAndEuler/blob/f9e8bc5b38b6e212696e8a30e3e91517af887bbd/NavierStokes/ComparatorR3Theorem.lean
- https://github.com/openai/NavierStokesAndEuler/blob/f9e8bc5b38b6e212696e8a30e3e91517af887bbd/NavierStokes/ComparatorTheorem.lean
- https://github.com/openai/NavierStokesAndEuler/blob/f9e8bc5b38b6e212696e8a30e3e91517af887bbd/formalization.yaml

IMIA has inspected these files but has not run the external Lean/Comparator build. The highest-value independent mathematical audit remains the core all-order PDE estimates, annular cancellation, smooth force extension, localization, and uniqueness argument. The theorem is forced breakdown for some data, not arbitrary unforced blow-up.
