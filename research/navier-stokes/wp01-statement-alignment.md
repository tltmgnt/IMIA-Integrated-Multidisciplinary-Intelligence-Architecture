# WP-01 — Formal-to-Clay statement alignment

**Disposition: preliminary structural mapping recorded; semantic equivalence remains under review.**  
**TECT-X: BLOCKED.** This document is an audit map, not an independent proof review or acceptance decision.

## Frozen references

- Clay source: Charles L. Fefferman, [official problem description](https://www.claymath.org/wp-content/uploads/2022/06/navierstokes.pdf), page 2, equations (1)–(11).
- Upstream formalization: `openai/NavierStokesAndEuler` commit `f9e8bc5b38b6e212696e8a30e3e91517af887bbd`.
- Challenge reference: `ComparatorChallenges/NavierStokes.lean`, blob `673fb19e26e60818d446363afd953f618719f99b`.
- Submitted definition dependency: `NavierStokes/ComparatorDefinitions.lean`, blob `d92c81ac99c1139e54c181c97d9021e975e23b7a`.
- Submitted declarations: `NavierStokes/ComparatorSolution.lean`, blob `cc232068cd384dbbddce2753b1fc4a4017c0f2d7`.

The WP-00 source freeze was amended to pin `NavierStokes/ComparatorDefinitions.lean`; this is a necessary proof dependency that the initial freeze omitted.

## Shared equation layer

| Clay requirement | Lean representation | Audit reading |
|---|---|---|
| (1) Navier–Stokes PDE | `NavierStokesExistenceAndSmoothness.navier_stokes` | Intended match; derivative/Laplacian conventions remain to be audited. |
| (2) Incompressibility | `div_free` | Divergence-free constraint. |
| (3) Initial condition | `initial_condition` | Pointwise equality at time zero. |
| (6), (11) Smoothness | `velocity_smooth`, `pressure_smooth` | `ContDiffOn ℝ ∞` on the closed half-space; boundary interpretation remains an obligation. |
| `nu > 0`, `n = 3` | `nu : ℝ`, `hnu : nu > 0`; `EuclideanSpace ℝ (Fin 3)` | Quantified viscosity and fixed three-dimensional domain. |

## Alternative C — whole space

Clay equations (4), (5), (6), and (7) are represented by:

- `InitialVelocityConditionDecay u₀`: smooth, divergence-free initial data with rapid spatial decay of all derivatives.
- `ForceConditionDecay f`: smooth force on `ℝ³ × [0,∞)` with rapid joint space-time decay of all derivatives.
- `NavierStokesExistenceAndSmoothnessRn`: the PDE, incompressibility, initial condition, smooth velocity and pressure, timewise (L^2) integrability, and a uniform-in-time kinetic-energy bound.

The theorem `NavierStokes.Comparator.navier_stokes_breakdown_R3` states, for each positive viscosity, that there exist admissible data and force for which no solution exists in that whole-space global smooth bounded-energy class.

**Assessment:** the quantifier pattern and the named data, forcing, and solution classes structurally match Clay's C. The exact equivalence of the Fréchet-derivative decay formulation to Clay's coordinate multi-index bounds, and the precise PDE/operator conventions, are not yet independently established.

## Alternative D — periodic domain

Clay equations (8), (9), (10), and (11) are represented by:

- `InitialVelocityConditionPeriodic u₀`: smooth, divergence-free, one-periodic initial data.
- `ForceConditionPeriodic f`: smooth, one-periodic force whose derivatives decay rapidly in time.
- `NavierStokesExistenceAndSmoothnessPeriodic`: the PDE, incompressibility, initial condition, smooth velocity and pressure, and periodicity of both fields.

**Pressure periodicity matters:** Clay's errata explicitly says pressure periodicity should be made explicit in equation (8). The Lean periodic solution structure requires it. This is a deliberate alignment requirement, not an optional strengthening to remove.

Unlike C, D does not impose the whole-space uniform kinetic-energy condition (7); the comparator's periodic solution class does not add that condition.

The theorem `NavierStokes.Comparator.navier_stokes_breakdown_periodic` has the corresponding existential witness / no-global-periodic-smooth-solution shape.

**Assessment:** the quantifier pattern and named periodic data, force, and solution classes structurally match Clay's D. Coordinate-derivative equivalence, PDE/operator conventions, and the closed-half-space smoothness interpretation remain open.

## Open equivalence obligations

| ID | Obligation | Why it matters |
|---|---|---|
| EQ-01 | Fréchet vs coordinate derivatives | Clay quantifies over coordinate multi-index derivatives; Lean uses iterated Fréchet derivatives. A norm/coordinate equivalence lemma is needed. |
| EQ-02 | PDE operators | Check time derivative on ([0,infty)), directional convection term, gradient, Laplacian sign, and variable ordering against equation (1). |
| EQ-03 | Closed-half-space smoothness | Establish the exact relationship between `ContDiffOn` on `univ × Ici 0` and the intended smoothness on the closed time half-line. |
| EQ-04 | Whole-space energy class | Prove the additional `MemLp` field is equivalent to, or follows from, the finite uniform energy requirement in (7), without changing the target. |
| EQ-05 | Periodic pressure | Retain and independently check the Clay erratum requirement. |
| EQ-06 | Comparator independence | Reproduce Comparator against the frozen challenge definitions and inspect the actual import/dependency closure. |

## WP-01 decision

- C/D statement maps: **recorded**.
- Exact formal equivalence: **not yet demonstrated**.
- Independent Lean build / Comparator run: **not run in this work package**.
- Independent PDE or expert review: **not run**.
- TECT-X: **BLOCKED**.
- Theorem acceptance: **NOT ACCEPTED**.

This work does not establish A or B. Forced alternatives C/D are not substitutes for the unforced global-regularity alternatives.
