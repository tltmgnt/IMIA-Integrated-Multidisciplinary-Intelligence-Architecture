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