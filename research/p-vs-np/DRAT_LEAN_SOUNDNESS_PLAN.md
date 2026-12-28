# Lean Formalization Plan: DRAT Soundness

## Objective

Prove soundness for accepted finite DRAT proof sequences, then separately establish that the Rust implementation refines the formal checker. These are distinct obligations.

## Formal model

Define variables and signed literals without partial integer negation; clauses as finite sets or duplicate-free lists; CNF databases with multiset/occurrence semantics where deletion requires it; assignments and satisfaction; unit propagation and conflict; RUP additions; RAT additions with explicit pivot and all active clauses containing its negation; deletion transitions; finite ordered proof steps; and terminal empty-clause condition.

## Theorem obligations

| ID | Obligation | Intended theorem |
|---|---|---|
| LE-DRAT-01 | Unit propagation soundness | Propagation conflict under assumptions implies database entails negation of assumptions |
| LE-DRAT-02 | RUP preservation | RUP addition preserves satisfiability |
| LE-DRAT-03 | Resolvent correctness | Pivot resolvents are correctly formed |
| LE-DRAT-04 | RAT preservation | RAT addition preserves satisfiability |
| LE-DRAT-05 | Deletion preservation | Removing an active clause preserves satisfiability |
| LE-DRAT-06 | Step preservation | Every accepted addition/deletion preserves satisfiability |
| LE-DRAT-07 | Sequence preservation | Every accepted prefix preserves satisfiability of initial CNF |
| LE-DRAT-08 | Refutation soundness | Accepted sequence deriving empty clause implies initial CNF is unsatisfiable |
| LE-DRAT-09 | Representation refinement | Parsed bytes correspond to abstract formal objects |
| LE-DRAT-10 | Rust correspondence | Executable accepted traces satisfy formal checker contract |

## Trust boundary

Lean kernel-checked theorems are formal evidence for the stated abstract model. Rust tests and bounded truth-table checks are executable evidence, not general theorems. Fixture agreement is differential evidence, not refinement proof. Correspondence is incomplete until parsing, integer representation, state transitions, and the executable procedure are connected.

## Completion requirements

Pin Lean/toolchain dependencies; build cleanly; list theorem names and assumptions; audit axioms; preserve build log and exact commit. A compiling file alone does not close a theorem obligation.
