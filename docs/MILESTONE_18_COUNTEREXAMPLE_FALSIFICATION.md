# Milestone 18 — Mathematical Counterexample & Falsification Engine Ω

## Objective

Search finite, explicitly bounded integer domains for witnesses that falsify a
caller-specified universal linear claim while satisfying declared assumptions.

## Mathematical contract

A claim has the form

\[
\forall x\in D,\quad A_1(x)\land\cdots\land A_m(x)\Rightarrow C(x),
\]

where D is a finite Cartesian product of integer intervals, each assumption
A_i is a linear relation using <=, >=, or ==, and C is a linear relation using
<=, >=, ==, <, or >.

A counterexample is an assignment in D satisfying every assumption while making
C false. The search is exhaustive only when every state in D is examined.

## Outcomes

- COUNTEREXAMPLE_FOUND: an explicit assignment falsifies the encoded claim.
- NO_COUNTEREXAMPLE_WITHIN_BOUNDS: the finite declared domain was exhausted.
- SEARCH_INCOMPLETE: the configured state budget ended before exhaustion.

A finite search without a counterexample does not prove an unbounded theorem.
A found witness only falsifies the exact encoded statement and assumptions; it
does not automatically reject a broader scientific theory.

## Integrity and governance

Results are canonically hashed. A result verifier detects mutation of the result
record and checks basic witness/domain consistency. Scientific acceptance remains
NOT_EVALUATED; no TECT-X transition or automatic claim rejection is authorized.

## Scope limitations

- Finite integer variables and linear arithmetic only.
- No real/complex arithmetic, nonlinear terms, quantifier elimination, or general
  theorem proving.
- No automatic translation from natural-language claims or Lean/Coq declarations.
- Witnesses and source assumptions require expert review.
- This engine performs exhaustive enumeration, not Z3/Lean/Coq execution.

## Validation

Run `pytest tests/test_counterexample_engine.py` and the full repository suite.
Tests cover witness discovery, bounded no-witness outcomes, budget exhaustion,
assumption filtering, strict inequalities, malformed models, and tamper detection.
Tests are authored; CI must execute them before merge.
