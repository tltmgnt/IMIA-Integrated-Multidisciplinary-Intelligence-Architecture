# Six Domain-Specific Computational Probes Ω

## Scope

This milestone introduces six distinct, standard-library-only computational
experiments. They replace the previous shared integer-optimization proxy with
small, domain-motivated computations. The computations are deliberately
bounded and explicitly do not solve or prove any Millennium Prize Problem.

## Engines

| Campaign | Bounded computation | Explicit limit |
|---|---|---|
| Riemann Hypothesis | Finite Dirichlet partial sums at selected critical-line heights | Not a zeta-zero finder or RH test |
| Navier–Stokes | Periodic 1-D viscous Burgers finite-difference evolution | Not 3-D incompressible Navier–Stokes |
| Yang–Mills | Seeded 2-D compact U(1) Wilson plaquette observable | Not 4-D non-Abelian Yang–Mills or a mass-gap calculation |
| Hodge | Exact rational chain/cochain calculation on a triangle | Not algebraic cycles on projective varieties |
| BSD | Elliptic-curve point counts over selected good finite fields | Not rank or analytic-order determination |
| P vs NP | Exhaustive assignment count for one bounded 3-CNF instance | Not a complexity-class separation |

## API

```python
from imia.domain_probes import run_domain_probe

result = run_domain_probe("navier-stokes", {
    "cells": 64,
    "steps": 120,
    "viscosity": 0.08,
})
```

Supported campaign IDs are the six stable IDs used by the campaign evidence
registry. Each result explicitly sets `scientific_discovery_claim`,
`solution_claim`, and `theorem_verified` to false.

## Assurance and interpretation

- Inputs have explicit bounds and invalid configurations are rejected.
- Arithmetic is exact where the task is algebraic (the Hodge toy complex);
  floating-point methods are identified for numerical probes.
- The U(1) and SAT experiments use deterministic seeds.
- The Burgers experiment reports its mass drift; this is a diagnostic, not a
  proof of numerical convergence or stability for the target PDE.
- Finite-field counts are reported only at good primes for the supplied
  nonsingular short Weierstrass curve.
- Passing tests validates software behavior on these bounded cases, not
  scientific claims about the Millennium Problems.

These engines are research scaffolds. They do not yet implement a complete
campaign lifecycle with independently operated reproductions, formal proof
artifacts, adversarial review, or expert validation.


## Six-campaign orchestration

Run all six domain probes with their bounded defaults:

```python
from imia.domain_probes import run_six_domain_probe_cycle

cycle = run_six_domain_probe_cycle("domain-cycle-2026-12-23-a")
print(cycle["campaigns_executed"], cycle["cycle_digest"])
```

The cycle record retains all six domain-specific result payloads. Cross-campaign
scientific analysis remains `NOT_PERFORMED`; a common orchestration envelope
does not establish a common scientific mechanism or theorem.
