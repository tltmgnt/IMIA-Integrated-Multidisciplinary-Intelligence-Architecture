# IMIA Ω Mathematics and Formal Reasoning Curriculum

**Audience:** mathematicians, mathematical scientists, computer scientists, students, and formal-methods researchers.

> This curriculum does not claim that IMIA proves arbitrary theorems or solves open problems. Every result must be stated over its exact domain and assumptions. Check current code and tests before assuming a method is implemented.

## 1. Competencies

Learners should be able to:
- formalize an informal question into definitions, domains, quantifiers, and assumptions;
- identify known lemmas, dependencies, and proof obligations;
- choose among exact, analytic, algebraic, combinatorial, probabilistic, numerical, and computational approaches;
- construct examples and search for counterexamples;
- state the scope of finite computation;
- create reproducible experiment records;
- distinguish proof-checker acceptance from semantic correctness of a formalization;
- compare competing approaches without collapsing their assumptions;
- report partial, conditional, negative, and inconclusive results honestly.

## 2. Mathematical investigation lifecycle

1. Register the exact question and its motivation.
2. Formalize objects, domains, assumptions, and quantifiers.
3. Map known results, definitions, references, and dependencies.
4. Identify subproblems, invariants, symmetries, constraints, and gaps.
5. Enumerate distinct solution routes and prerequisites.
6. Explore with examples, symbolic computation, numerical experiments, or bounded search.
7. Search for counterexamples and hidden assumptions.
8. Develop a complete argument or formal proof artifact.
9. Verify inferences, dependencies, formal environment, and correspondence.
10. Obtain independent scrutiny.
11. Record the exact supported conclusion and remaining obligations.

## 3. Core modules

### M1 — Mathematical question formulation
Topic versus problem versus conjecture; domain, codomain, quantifiers, boundary conditions, definitions.
Exercise: turn “understand prime gaps” into three distinct formal research questions.

### M2 — Proof literacy
Direct proof, contradiction, contrapositive, induction, construction, uniqueness, necessity, sufficiency, quantifier negation.
Exercise: identify the logical error in inferring a universal statement from examples.

### M3 — Exact and symbolic computation
Integers, rationals, polynomial rings, finite fields, canonical forms, exact equality, floating-point approximation.
Exercise: compare exact polynomial identity checking with floating-point evaluation.

### M4 — Numerical mathematics
Conditioning, stability, convergence, truncation, roundoff, error bounds, sensitivity, interval methods.
Exercise: perturb input precision and report stability and error bounds.

### M5 — Optimization and combinatorial search
Feasibility, objective functions, constraints, exhaustive enumeration, state-space size, complexity, resource limits, optimality certificates.
Exercise: solve a small finite integer optimization problem and state exactly what the state budget covers.

### M6 — Algebra and structure
Groups, rings, fields, modules, vector spaces, homomorphisms, invariants, quotient structures.
Exercise: define an invariant that distinguishes two candidate structures.

### M7 — Analysis and differential equations
Limits, continuity, compactness, convergence, differentiation, integration, ODE/PDE, boundary conditions, existence, uniqueness, regularity.
Exercise: compare numerical solutions under two boundary-condition choices.

### M8 — Probability and statistics
Probability spaces, random variables, distributions, estimation, testing, Bayesian inference, dependence, selection bias.
Exercise: explain why a simulation cannot prove a universal probability identity.

### M9 — Graphs, topology, and networks
Connectivity, paths, cycles, graph invariants, spectral properties, topological spaces, continuity, compactness, homology.
Exercise: compare two graph models of one system and identify information lost.

### M10 — Formal methods and proof assistants
Syntax, semantics, inference rules, axioms, type theory, proof objects, trusted kernels, imported libraries, formalization gaps.
Exercise: formalize a simple proposition in a supported environment and record the exact statement and toolchain.

### M11 — Computational experimentation
Hypothesis generation, preregistration, exhaustive search, random sampling, baselines, held-out cases, reproducible environments.
Exercise: produce a finite search report with the complete search domain.

### M12 — Research synthesis
Literature maps, dependency graphs, competing strategies, conditional lemmas, partial results, peer review, independent reproduction.
Exercise: create a proof-obligation ledger for a theorem with at least three dependencies.

## 4. Method-selection matrix

| Problem structure | Candidate methods | Essential caveat |
|---|---|---|
| Finite, small domain | Exhaustive search | Complete only for the declared finite domain |
| Linear constraints | Exact linear algebra or optimization | Check integrality, feasibility, solver guarantees |
| Polynomial identity | Exact algebraic normalization or proof | Preserve coefficient ring and assumptions |
| Nonlinear equations | Symbolic, interval, numerical, analytic | Numerical roots need existence and error analysis |
| Asymptotic statement | Analytic estimates and inequalities | Finite samples do not establish asymptotics |
| Random process | Probability theory and simulation | Simulation is not a substitute for proof |
| Graph property | Combinatorial proof and exact search | Search scope and graph class must be explicit |
| Differential equation | Analytic theory and validated numerics | Boundary conditions and regularity matter |
| Formal proposition | Proof assistant | Formal statement must match intended claim |
| Open conjecture | Multiple routes and proof obligations | A method score does not imply truth |

## 5. Proof-obligation ledger

| ID | Claim or lemma | Assumptions | Required argument | Evidence | Status |
|---|---|---|---|---|---|
| PO-001 | Main proposition | Explicit list | Complete proof | Proof artifact/review | OPEN |
| PO-002 | Supporting lemma | Explicit list | Derivation | Formal or written proof | OPEN |
| PO-003 | Boundary case | Explicit list | Case analysis | Verified calculation | OPEN |
| PO-004 | Computational observation | Finite domain | Exact enumeration | Reproducible artifact | EVIDENCE ONLY |

Possible states: OPEN, DRAFT, FORMALIZED, CHECKED, REVIEWED, REJECTED, INCONCLUSIVE. Define transition rules; labels are not self-authenticating.

## 6. Counterexample protocol

1. Restate the claim with exact quantifiers.
2. Identify domain and assumptions.
3. Search small or constrained cases first.
4. Use independent implementations or exact arithmetic where possible.
5. Minimize candidate counterexamples.
6. Verify against formal definitions.
7. Record software, version, inputs, and environment.
8. Determine whether it refutes the exact claim or only an unstated variant.
9. Preserve the original claim and its history.
10. Request independent review.

A counterexample refutes a proposition only if it satisfies that proposition's assumptions and domain.

## 7. Formal-verification checklist

- [ ] Exact proposition and definitions recorded.
- [ ] Quantifiers and domains explicit.
- [ ] Axioms and imported dependencies enumerated.
- [ ] Toolchain and library versions pinned.
- [ ] Proof checker accepts the artifact.
- [ ] Checked theorem matches intended theorem.
- [ ] No unsupported external oracle silently trusted.
- [ ] Assumptions visible to reviewers.
- [ ] Independent mathematical review obtained.
- [ ] Conclusion no broader than formal statement.

## 8. Bounded-to-broader research discipline

A bounded result can seed broader research. It cannot be promoted to a universal theorem merely because the finite search is large.

Record the finite domain, variables, constraints, algorithm, completeness argument, resource budget, termination behavior, output, independent recheck, proposed generalization, and additional proof obligations.

Use distinct labels for BOUNDED_RESULT, CONJECTURE, CONDITIONAL_THEOREM, and PROVED_THEOREM.

## 9. Capstone projects

1. **Finite combinatorics:** enumerate a graph property for a declared finite family and seek a counterexample to a generalization.
2. **Polynomial identities:** compare exact and approximate identity tests.
3. **Optimization:** solve a bounded integer program and verify feasibility and optimality over the finite domain.
4. **Validated numerics:** compare floating-point output with interval bounds.
5. **Formalization:** formalize a textbook theorem and inspect imported assumptions.
6. **Open-problem preparation:** construct a literature map and proof-obligation ledger without claiming a solution.

## 10. Mathematical report template

- Exact theorem, conjecture, or question
- Definitions and assumptions
- Known results and references
- Proof strategy or computational method
- Lemmas and dependencies
- Counterexample search
- Exact domain and resource bounds
- Formal artifacts and toolchain
- Independent checks and reviewer status
- What is proved, conditional, observed, or unknown
- Remaining proof obligations

**Core rule:** computation can discover patterns, refute universal claims with valid counterexamples, and support proof development. A valid argument establishes a theorem.
