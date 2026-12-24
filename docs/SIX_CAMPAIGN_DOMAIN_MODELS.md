# Six-Campaign Domain Model Execution

**Implementation status:** bounded domain-model execution implemented in W9.3.  
**Assurance status:** theorem-level assurance remains BLOCKED.  
**Scope:** six finite model families that represent the mathematical objects named by the registered Millennium statements; none proves or refutes a universal claim.

## Execution

Run from the repository root:

```bash
python -m imia.six_campaign_cycle --out research/cycles
pytest -q tests/test_domain_campaign_models.py
```

The cycle now records both the legacy probe (always `SMOKE_TEST_ONLY`) and a separately labeled `DOMAIN_FAITHFUL_BOUNDED` model record for each campaign. Each model is checked against the versioned contract in `src/imia/domain_model.py`; its canonical result digest is retained in the campaign dossier. Same-runtime replays, independent reproductions, formal verification, and expert review remain separate statuses.

## Model families and bounded scope

| Campaign | Implemented mathematical object | Bounded computation | Explicit non-claim |
|---|---|---|---|
| Riemann Hypothesis | Riemann zeta through the Dirichlet eta identity on Re(s)>0 | Binary64 truncation at two heights, comparing N and 2N terms | No certified zero or rigorous truncation bound |
| Navier–Stokes | 3D incompressible Navier–Stokes Fourier-Galerkin ODE on periodic T^3 | Symmetric finite Fourier modes, seeded divergence-free data, one explicit time step | No PDE convergence theorem, global regularity, or singularity |
| Yang–Mills | Four-dimensional SU(2) Wilson lattice gauge action | Periodic 2^4 lattice, unit-quaternion links, plaquette action | No continuum limit, quantum measure construction, or mass gap |
| Hodge | Rational Hodge and divisor cycle classes on smooth projective P^1 x P^1 | Exact Fraction arithmetic and rational cycle-span membership | No result for arbitrary varieties or codimensions |
| BSD | Elliptic curve y^2=x^3-x over Q | Exact point counts and a_p at selected good primes | No rank, analytic order, or leading-term verification |
| P vs NP | 3-CNF satisfiability and witness verification | Uniform exhaustive enumeration for 4, 6, 8, 10, and 12 variables | No general polynomial algorithm or complexity lower bound |

## Evidence fields

Every model record includes its model identifier/version, mathematical object, parameters, assumptions, required contract components, output, executable checks, limitations, and separate execution, internal-verification, independent-reproduction, formal-verification, expert-review, and scientific-disposition fields.

A model is marked `PASS` only when its bounded executable checks and structural contract validation pass. That status means only that the stated finite model ran and passed its declared checks. It does not establish that the model settles the registered theorem statement. SHA-256 digests support integrity checking; they do not authenticate the author or prove scientific validity.

## Remaining gates

1. Independent implementations and independently authored reference verifiers for each model.
2. Frozen input fixtures, mutation/adversarial tests, and independent output comparison.
3. Validated numerical error bounds where numerical conclusions are used.
4. Formal proof artifacts for actual mathematical lemmas, checked in the declared trusted kernel.
5. Independent domain-expert review of model-to-statement fidelity and any theorem-level argument.

Until those gates are satisfied, the six research tracks remain BLOCKED for theorem-level assurance.