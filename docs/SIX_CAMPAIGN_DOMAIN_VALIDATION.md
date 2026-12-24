# Six-Campaign Domain Validation Contract

**Status:** acceptance contract with W9.3 bounded model execution implemented  
**Scope:** the six Millennium-problem research workspaces and their bounded computational campaigns  
**Non-goal:** this document does not propose, imply, or certify a solution to any Millennium problem.

## 1. Why this contract exists

The current six-campaign smoke probes are intentionally finite examples:

| Track | Current probe | Explicit limitation |
|---|---|---|
| Riemann Hypothesis | finite reciprocal-square sum | does not compute or control nontrivial zeta zeros |
| Navier–Stokes | one-dimensional periodic discrete diffusion | is not the three-dimensional incompressible Navier–Stokes problem |
| Yang–Mills | finite U(1) plaquette | is not a nonabelian four-dimensional continuum quantum field theory |
| Hodge | boundary of a simplicial triangle | is not a rational Hodge class or algebraic-cycle construction |
| Birch–Swinnerton-Dyer | point count for one curve over F7 | does not determine Mordell–Weil rank or the L-function order of vanishing |
| P vs NP | exhaustive enumeration of one three-variable SAT instance | does not establish a complexity-class separation or collapse |

These are useful software smoke tests. They are not domain-faithful mathematical experiments and must not be presented as such. Same-runtime replay demonstrates repeatability of the same implementation, not independent reproduction.

## 2. Required campaign record

Every campaign run MUST preserve the following fields in a versioned, canonical record:

- `campaign_id`, `problem_id`, exact problem-statement version, and statement source URL/date.
- `model_id`, model version, mathematical definitions, assumptions, quantifiers, domain, boundary/initial conditions where applicable, and declared scope.
- `method_id`, algorithm and implementation version, parameter values, resource limits, and rationale for method selection.
- Input dataset or generated-fixture identifier, immutable content digest, generation procedure, and provenance.
- Environment/toolchain metadata, dependency lock digest, platform, precision, random seed, and determinism declaration.
- Candidate output, independently computed verification output, residuals/error bounds, counterexamples, and explicit unsupported cases.
- Evidence references, reviewer identity/role, review date, decision, rationale, and any conflicts of interest.
- Separate statuses for execution, internal verification, independent reproduction, formal verification, expert review, and scientific claim disposition.

Unknown fields MUST remain unknown. A digest is an integrity aid, not source authentication. A successful test or replay MUST NOT promote a mathematical claim.

## 3. Domain-faithful model requirements

### 3.1 Riemann Hypothesis

A campaign must state which equivalent criterion or analytic object it investigates and how it connects to the registered statement. Finite zero computations must retain precision, zero-index range, interval/error bounds, and method provenance. Any universal conclusion requires a separately reviewed argument controlling all nontrivial zeros; finite computation alone cannot discharge that obligation.

### 3.2 Navier–Stokes existence and smoothness

A campaign must freeze the exact Clay formulation, dimension, domain, incompressibility condition, forcing, initial-data class, regularity assumptions, and solution concept. Numerical work must identify discretization, stability/CFL conditions, resolution, convergence study, conservation/energy diagnostics, and validated error bounds where claimed. A lower-dimensional diffusion surrogate is not an admissible substitute for the registered 3D problem.

### 3.3 Yang–Mills existence and mass gap

A campaign must identify the compact simple gauge group, spacetime dimension, action/observables, gauge treatment, axiomatic or constructive framework, regulator, and continuum-limit obligations. Lattice or perturbative experiments must preserve finite-volume, discretization, scaling, and extrapolation uncertainties. Abelian finite plaquettes are smoke tests only and cannot discharge nonabelian continuum existence or mass-gap obligations.

### 3.4 Hodge Conjecture

A campaign must identify the smooth projective complex variety, dimension, codimension, rational cohomology class, Hodge-type condition, and coefficient conventions. Computations must preserve the cohomology basis, cycle-class map, intersection data, and exact arithmetic or certified numerical bounds. A simplicial boundary identity is not evidence that a rational Hodge class is algebraic.

### 3.5 Birch and Swinnerton-Dyer

A campaign must identify an elliptic curve over Q with a minimal model and conductor, the rank-related objects, the L-function normalization, analytic continuation/functional-equation assumptions, and the exact BSD statement variant under study. Finite-field point counts must identify primes, local factors, bad-prime handling, precision, and the limited inference being made. They do not alone establish rational rank or the order of vanishing at s=1.

### 3.6 P versus NP

A campaign must state the computational model, language/problem, reductions, resource bounds, and whether it investigates an upper bound, lower bound, completeness result, or restricted model. Finite SAT enumeration may validate an instance solver but cannot establish a general complexity-class statement. Lower-bound claims require explicit quantifiers over the relevant algorithm/model class and a proof that covers the full class.

## 4. Independent reproduction protocol

An independent reproduction MUST be performed by a separately implemented verifier or an independent team that did not author the candidate implementation. It must:

1. Receive the frozen statement, model, inputs, assumptions, and protocol before seeing the candidate result where feasible.
2. Use a separately authored implementation, proof checker, or independently derived calculation; calling the same function twice is not independent.
3. Record its own environment, toolchain, inputs, parameters, outputs, and artifact digests.
4. Compare results using predeclared exact-equality or tolerance/error-bound criteria.
5. Preserve discrepancies and failed reproductions; do not overwrite them with later successful runs.
6. State the scope reproduced and what remains untested.

For deterministic finite fixtures, use a separately written reference implementation and adversarial fixtures. For stochastic or numerical work, predeclare seeds, distributions, tolerances, sample sizes, and uncertainty analysis. For formal proofs, independently check the exact theorem statement, imports, axioms, dependencies, and proof artifact in the declared trusted kernel.

A reproduction record must identify the independence basis. A second run in the same process, same code path, or same implementation is classified as `SAME_RUNTIME_REPLAY`, never `INDEPENDENT_REPRODUCTION`.

## 5. Fail-closed evidence states

Track these dimensions independently; do not collapse them into a single green check:

- Execution: `NOT_RUN | PASS | FAIL | ERROR`
- Internal verification: `NOT_RUN | PASS | FAIL | INCONCLUSIVE`
- Independent reproduction: `NOT_RUN | PASS | FAIL | INCONCLUSIVE`
- Formal verification: `NOT_APPLICABLE | NOT_RUN | PASS | FAIL | INCONCLUSIVE`
- Expert review: `NOT_REQUESTED | PENDING | ACCEPTED | REJECTED | NEEDS_REVISION`
- Scientific disposition: `PROPOSED | SUPPORTED_IN_SCOPE | CONTRADICTED_IN_SCOPE | INCONCLUSIVE | BLOCKED`

The problem-level solution claim remains false unless all problem-specific proof obligations are discharged, the exact statement is verified, the proof is checked in an appropriate trusted system where feasible, and independent expert review accepts the complete argument. A green CI run is evidence about software checks only.

## 6. Acceptance gates for the next implementation increment

### Gate A — model fidelity

- Each campaign references a versioned, problem-specific model contract.
- The contract explicitly maps the model to the registered target and identifies every known gap.
- Tests reject surrogate probes when they are submitted under a theorem-level model identifier.
- The six existing smoke probes remain available but are labeled `SMOKE_TEST_ONLY`.

### Gate B — independent verification

- Each supported bounded model has a separately authored verifier with no shared candidate-generation function.
- Mutation tests demonstrate that altered inputs, outputs, assumptions, or evidence digests are detected.
- The system records independent reproduction separately from same-runtime replay.
- At least one blinded fixture per supported model is evaluated against a frozen expected result.

### Gate C — evidence integrity and reporting

- Campaign dossiers preserve immutable inputs, model/version identifiers, toolchain metadata, outputs, verification records, and limitations.
- Dashboard counts distinguish smoke tests, domain-faithful experiments, independent reproductions, formal checks, and expert reviews.
- No count or status implies theorem progress unless its explicit mathematical acceptance criteria are met.

## 7. Current disposition

This document is a proposed acceptance contract. It does not implement the domain models, independent verifiers, or external expert review. Until those components exist and pass their gates, the six-campaign program remains `BLOCKED` for theorem-level assurance. The existing finite probes may continue to run as software smoke tests only.

## 8. W9.3 bounded model execution

The repository now includes `src/imia/domain_campaign_models.py`, which executes six bounded model families and validates each submission against the versioned contracts in `src/imia/domain_model.py`. The cycle runner retains the legacy probes as `SMOKE_TEST_ONLY` and records the new model outputs separately as `DOMAIN_FAITHFUL_BOUNDED`.

The model families are:
- Riemann: Dirichlet eta representation of the zeta function with finite truncation comparison; no certified zero or rigorous tail bound.
- Navier–Stokes: three-dimensional incompressible Fourier-Galerkin ODE on periodic T^3 with finite symmetric modes and one explicit step.
- Yang–Mills: four-dimensional SU(2) Wilson plaquette action on a finite periodic lattice.
- Hodge: exact rational cycle-class span computation for a concrete smooth projective P^1 x P^1 example.
- BSD: exact good-prime point counts and local coefficients for an elliptic curve over Q.
- P vs NP: uniform exhaustive evaluation and witness verification for a bounded family of 3-CNF instances.

The cycle stores the model record, contract-validation outcome, SHA-256 digest, execution status, and separate independent-reproduction/formal-review statuses. A bounded model can pass its finite checks while the theorem-level assurance state remains BLOCKED. These models do not establish the universal Clay statements.

Run the focused suite with:

```bash
pytest -q tests/test_domain_campaign_models.py
```

The implementation does not yet satisfy the independent-reproduction gate: no independently authored verifier or external mathematical reviewer is represented by these runs.
