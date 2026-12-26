# SAT Structural Analysis — Initial Protocol

**State:** proposed research. No new invariant or complexity result is claimed.

## Question

Can a precisely defined structural feature of SAT instances distinguish useful classes of instances while remaining robust under the reductions needed for a P versus NP argument? Benchmark correlation alone is not a theorem.

## Canonical representation

For CNF formulas, preserve:
- variables and clauses, literal polarity, and multiplicity policy;
- variable-clause incidence bipartite graph;
- primal and dual graphs with explicit construction conventions;
- connected components, degree distributions, separators;
- treewidth/pathwidth only with algorithm, bounds, and exactness status;
- resolution proof artifacts only when actual proof objects are available;
- satisfiability labels and dataset provenance.

Every normalization must preserve satisfiability, with a written equivalence argument.

## Candidate feature families

1. Incidence topology: components, separators, cycles, expansion proxies.
2. Width: treewidth, pathwidth, and related decomposition measures.
3. Resolution: proof width, length, and clause-space.
4. Constraint interaction: overlap, polarity, propagation.
5. Symmetry: automorphisms and correctness-preserving symmetry breaking.
6. Reduction behavior: invariance or quantitative distortion under standard reductions.

## Falsifiable hypothesis record

For each candidate I(F), specify its mathematical definition, encoding sensitivity, relation to known parameters, conjectured implication, counterexample strategy, and relevant prior literature. Do not claim novelty before literature review.

## Experiment protocol

Record dataset source/version/license/hash, generation procedure, input digest, source commit, toolchain, seed, resource limits, command, raw output, and replay information. Include satisfiable and unsatisfiable cases and avoid train/test leakage.

A bounded experiment may falsify a conjecture or discover patterns. Failure to find a counterexample is not proof.

## Proof obligations

1. Define the formula domain and encoding.
2. Define the invariant independently of the desired conclusion.
3. Prove normalization and encoding-independence claims.
4. Establish behavior under reductions with exact bounds.
5. Prove the algorithmic or lower-bound implication.
6. Show whether the result covers general SAT or only a restricted family.
7. Audit quantifiers, uniformity, and hidden assumptions.
8. Conduct adversarial counterexample search and independent review.

## First milestone

Start with incidence separators and width measures. Produce a literature-grounded definition and counterexample register before implementing a new metric.

## 8. Literature-grounded baseline (reviewed 2026-12-26)

The initial proposal must be narrowed in light of established work:

- SAT is fixed-parameter tractable when parameterized by primal, dual, or incidence treewidth when an appropriate decomposition is available. Dynamic programming over decompositions is a known baseline; bounded-width tractability is not a new discovery.
- For #SAT, incidence-treewidth algorithms are established. Slivovsky and Szeider (SAT 2020) improved the exponential dependence for incidence-treewidth model counting from the earlier 4^k factor to 2^k using zeta transforms and covering products.
- Ganian and Szeider (Artificial Intelligence, 2021) studied consensus/conflict graph widths and introduced h-modularity, a community-inspired structural parameter with FPT algorithms for SAT and #SAT. Therefore, merely proposing “community structure” or clause-interaction graphs is not novel.
- SAT 2026 work on canonical generalizations of OBDDs and factor-width parameters further demonstrates ongoing refinement of structured representations and bounded-width algorithms.

**Consequence for this project:** do not treat incidence treewidth, separators, community structure, consensus/conflict graphs, or OBDD-style width as new invariants. Treat them as baselines. A candidate contribution must identify a sharply defined gap relative to these results, state its parameter and algorithmic/proof consequence, and survive comparison against existing parameters.

## 9. Refined candidate direction

The next defensible question is comparative rather than “invent another graph score”:

> Is there a reduction-aware, representation-sensitive but encoding-robust parameter or certificate that strictly improves a known SAT tractability/algorithmic bound on a clearly delimited instance class, without implying an unsupported general P-versus-NP result?

Investigate:
1. Whether known parameters (primal/dual/incidence treewidth, h-modularity, consensus/conflict width, factor width) are incomparable on explicit formula families.
2. Whether a combined parameter has a provable algorithmic benefit not already implied by a known parameter.
3. Whether decomposition construction cost is included, or a decomposition is assumed as input.
4. Whether the parameter is efficiently computable, approximable, or only existential.
5. Whether reductions preserve or quantitatively distort the parameter.

The initial outcome may be a negative result showing a proposed measure is dominated by an existing parameter. Such a result is useful and should be recorded.

## 10. No novelty claim

This literature review is preliminary, not exhaustive. Before publication, verify primary sources, theorem statements, assumptions, and references. The project makes no claim that a new structural parameter has been discovered.
