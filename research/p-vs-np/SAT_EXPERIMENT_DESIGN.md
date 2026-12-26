# SAT Structural Comparison — Experiment Design

**Purpose:** test whether a candidate structural descriptor adds explanatory or algorithmic value beyond established parameters. This is exploratory engineering, not proof of P versus NP.

## A. Baseline feature extraction

For every normalized CNF instance, record:

- n variables, m clauses, literal count, clause-width histogram;
- primal, dual, and incidence graph sizes and degree summaries;
- connected-component counts and separator statistics;
- exact treewidth only when certified; otherwise record algorithm, upper/lower bounds, timeout, and decomposition certificate;
- h-modularity / community decomposition only when a faithful implementation and definition are available;
- consensus/conflict graph parameters where feasible;
- solver result and resource metrics, with solver/version/configuration.

Do not compare numbers from incompatible graph conventions or approximations as if they were exact.

## B. Dataset strata

Use multiple separately reported families:
1. Public SAT Competition benchmark instances with source/version/license and digest.
2. Random k-SAT generated with documented distributions and seeds.
3. Structured industrial/application instances where licensing permits.
4. Synthetic graph-derived CNFs designed to create controlled width/separator profiles.
5. Adversarially generated pairs with similar summary statistics but different SAT outcomes.

Never merge strata without preserving labels and provenance. Avoid training/test leakage by source family and generator seed.

## C. Hypothesis template

For a candidate parameter p(F), register:

- exact definition and encoding;
- invariance under variable renaming and clause permutation;
- behavior under duplicate clauses, tautologies, subsumption, and equivalent formula transformations;
- relation to known parameters;
- computational cost of evaluating p(F);
- whether a decomposition/certificate is required;
- proposed theorem or algorithmic consequence;
- counterexample family and falsification criteria.

## D. Comparison protocol

1. Compare p(F) against primal, dual, incidence treewidth, h-modularity, consensus/conflict graph width, and known representation widths.
2. Identify domination, equivalence, and incomparability with explicit formula families.
3. Evaluate correlation with solver runtime only as empirical evidence; control for instance size and family.
4. Report out-of-family generalization separately.
5. Include negative and null findings.
6. If proposing an algorithm, account for preprocessing and decomposition-finding cost in the total runtime.

## E. Formal obligations

A claimed FPT algorithm must provide a runtime of the form f(k)·|F|^c for a fixed c, with a computable parameter k and exact correctness proof. If the decomposition is assumed as input, state that explicitly. If a parameter is only an upper bound or heuristic estimate, do not substitute it for the exact theorem parameter.

A claimed lower bound must specify the parameterized complexity assumption and target model. W[1]-hardness for a parameterized problem does not itself prove P != NP.

## F. Reproducibility

Store raw formulas or stable public identifiers, SHA-256 digests, normalizer version, source commit, dependency lockfile, seed, command, resource limits, stdout/stderr, exit status, and machine metadata. Every aggregate table must be regenerable from retained raw records.

## G. Stop conditions

Stop and revise the hypothesis if:
- the candidate is a known parameter under another name;
- it is dominated by a known parameter with no compensating algorithmic benefit;
- results depend on an encoding artifact;
- decomposition cost erases the claimed speedup;
- performance gain appears only on a selected benchmark split;
- no precise theorem consequence can be stated.

The goal of this milestone is a defensible comparative result, including a possible proof of redundancy—not an invented claim of novelty.
