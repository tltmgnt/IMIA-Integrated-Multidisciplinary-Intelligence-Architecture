# Milestone 149 — Millennium Problem-specific research adapters

## Purpose

This milestone adds a canonical, problem-specific registry for all seven Millennium Prize Problems. Each adapter defines a concise statement summary, research scope, known boundary conditions, research tracks, and evidence requirements. It creates a structured research specification without claiming that a candidate is correct or a problem is solved.

## Registry

| Problem | Registry status | Adapter emphasis |
|---|---|---|
| Riemann Hypothesis | OPEN | Zeta zeros, analytic number theory, zero-free regions |
| P versus NP | OPEN | Complexity models, reductions, circuit/proof lower bounds |
| Navier–Stokes existence and smoothness | OPEN | 3D incompressible PDE, regularity, qualifying breakdown |
| Yang–Mills existence and mass gap | OPEN | Constructive QFT, continuum construction, spectral gap |
| Hodge Conjecture | OPEN | Rational Hodge classes and algebraic cycle classes |
| Birch and Swinnerton-Dyer | OPEN | Elliptic curves, analytic/algebraic rank, leading coefficient |
| Poincaré Conjecture | SOLVED | Historical proof structure and positive-control formalization |

The six open problems remain explicitly OPEN in the registry. The Poincare Conjecture is marked SOLVED and is not treated as an open research target.

## Research specifications

The create_research_spec function binds a research question and scoped conjecture/target to the selected adapter. It carries the adapter's required research tracks and evidence categories and computes a deterministic SHA-256 digest.

Every specification preserves proof_validity=NOT_VERIFIED and claim_state_mutated=false, along with canonical problem status and scope boundary.

The solved Poincare adapter is restricted to historical proof reconstruction, formalization, coverage, or reproduction work. It rejects a new-solution framing.

## Evidence discipline

Problem-specific requirements are checklists for research planning, not automatic proof validators. Examples:

- Riemann: finite zero computations do not establish the universal statement.
- P versus NP: finite search and restricted-model lower bounds are insufficient.
- Navier–Stokes: numerical simulations or two-dimensional regularity do not settle the three-dimensional problem.
- Yang–Mills: perturbation theory and lattice evidence alone do not prove the required continuum construction and mass gap.
- Hodge: the rational conjecture must not be conflated with the stronger integral Hodge conjecture.
- BSD: finite database agreement or partial rank results do not prove the general rank equality and leading-term formula.
- Poincare: the proven theorem is a historical/validation benchmark.

## Integration boundary

This milestone supplies metadata and research contracts. It does not yet generate conjectures, translate arbitrary mathematics into Lean, run proof search, certify proof artifacts, or invoke the Milestone 146–148 pipeline. Those integrations require explicit problem-specific statement encodings and verified adapters. No Millennium Problem solution is claimed.

## Running tests

    python -m unittest tests.test_millennium_adapters

The tests validate registry metadata and safety boundaries using synthetic inputs; they are not mathematical proofs.

## Next work

Milestone 150 should integrate problem-specific benchmark suites, formal statement artifacts, reference cases, external validation, and independently reviewed adapter conformance. It must keep problem status and proof validity separate from computational evidence and research readiness.
