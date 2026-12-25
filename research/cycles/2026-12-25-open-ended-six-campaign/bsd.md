# Campaign 5 — Birch and Swinnerton-Dyer

Status: WEAK RANK EQUALITY EXTERNALLY REPLAYED 48/48; HUMAN UNDERSTANDING ONGOING; REFINED FORMULA OPEN

## Exact target

For an elliptic curve E/Q, the rank conjecture states that the rank of E(Q) equals the order of vanishing at s=1 of L(E,s). The official Wiles description separately records the refined leading-coefficient formula involving the Tate-Shafarevich group, regulator, periods, torsion, and local factors.

Official statement: https://www.claymath.org/wp-content/uploads/2022/05/birchswin.pdf

## Public rank-equality claim

OpenAI's 19 December 2026 manuscript claims the rank equality for every elliptic curve over Q, proving two inequalities separately:
- independent rational points force initial Taylor coefficients of L(E,s) to vanish;
- vanishing of initial Taylor coefficients yields independent rational points.

The manuscript README explicitly says the leading coefficient remains undetermined in general. The public Lean scope guide additionally claims finiteness of Tate-Shafarevich groups for abelian varieties over number fields, Selmer-corank/rank equality, and an elliptic-curve Riemann hypothesis; these companion claims require their own exact statement audits.

Sources:
- https://github.com/openai/math/tree/main/preprints/On-the-Birch-and-Swinnerton-Dyer-Conjecture-for-elliptic-curves-over-Q-December-19-2026
- https://github.com/openai/math/blob/main/lean/docs/386.md
- https://github.com/openai/math/blob/main/history.md

## Highest-value research routes

1. Rank upper bound: reconstruct the argument from analytic vanishing to algebraic points, auditing Selmer bounds, Euler systems, and finiteness inputs.
2. Rank lower bound: reconstruct the argument from independent points to vanishing order, auditing heights, regulators, and analytic continuation.
3. Iwasawa/Euler systems: identify where norm-compatible classes or Selmer control enter and which hypotheses are needed.
4. Leading coefficient: separately study the full BSD formula; rank equality alone does not determine the leading coefficient.
5. Tate-Shafarevich finiteness: audit this as a distinct, stronger claim with exact number-field and abelian-variety hypotheses.
6. Function-field comparison: distinguish function-field BSD results from number-field statements.

## Critical proof obligations

- Compare exact Lean theorem statements to the official rank conjecture and its conventions.
- Pin all source commits, imports, axioms, and dependency graphs.
- Reconstruct both inequalities independently.
- Audit companion papers on symmetric powers, Tate-Shafarevich groups, and positive-characteristic Tate statements.
- Check for circular use of an elliptic-curve RH assumption or any stronger analytic hypothesis.
- Preserve the distinction between rank equality and the refined leading-coefficient formula.

The rank equality is a public proof claim under review; the refined formula is not promoted by it.


## Exact Lean theorem inspected

At the pinned OpenAI Math repository commit 25d68c071b4859f800ddbe07a3d51f37830104d2, the file lean/OAI/NumberTheory/BSD/WeakBSD.lean defines WeakBSD as the existence of a meromorphic continuation agreeing with the elliptic-curve L-series in the half-plane of absolute convergence, with meromorphic order at s=1 equal to the Mordell–Weil module rank. Its theorem weakBSD is proved by applying OAI.NumberTheory.BSD.RADCOM.main.

The corresponding statement file defines MainStatement as uniqueness/existence of the elliptic L-function and equality between analytic order at one and the point rank, for every elliptic curve over Q. The ComparatorChallenges/BSD.lean file contains a sorry-based reference challenge, not the submitted solution; the actual proof module is WeakBSD.lean. This distinction must be preserved in the audit.

Pinned artifacts:
- https://github.com/openai/math/blob/25d68c071b4859f800ddbe07a3d51f37830104d2/lean/OAI/NumberTheory/BSD/WeakBSD.lean
- https://github.com/openai/math/blob/25d68c071b4859f800ddbe07a3d51f37830104d2/lean/OAI/NumberTheory/BSD/Statement.lean
- https://github.com/openai/math/blob/25d68c071b4859f800ddbe07a3d51f37830104d2/lean/OAI/NumberTheory/BSD/RADCOM.lean

The Lean scope guide also reports that the formalization proves an elliptic-curve Riemann hypothesis for completed L-functions and finiteness of Tate–Shafarevich groups for abelian varieties over number fields. These are substantial companion claims, not automatic corollaries of the Clay rank statement for review purposes. The proof dependency graph and their exact formal statements must be audited independently.


## Updated independent formal-check audit — 25 December 2026

**Disposition: WEAK BSD RANK EQUALITY FORMALLY REPLAYED EXTERNALLY; HUMAN UNDERSTANDING ONGOING; REFINED LEADING-COEFFICIENT FORMULA OPEN.**

At OpenAI Math commit `25d68c071b4859f800ddbe07a3d51f37830104d2`, `lean/OAI/NumberTheory/BSD/WeakBSD.lean` proves the weak rank statement by applying `OAI.NumberTheory.BSD.RADCOM.main`. The result states that for every elliptic curve over ℚ, the order of vanishing at one of the meromorphic continuation of its L-series equals the Mordell–Weil rank.

Andrew Sutherland (MIT) reports 48 of 48 checks passed across six challenges, including BSD, using Comparator, two statement-comparison tools, and four additional kernels. The same checks were repeated on 24 December on fresh isolated machines in different AWS zones, using byte-identical solution exports and challenge sources.

Source: https://math.mit.edu/~drew/openai-bsd/index.html

This is independent external machine verification, not an IMIA reproduction receipt or a human-readable reconstruction. The refined leading-coefficient formula remains a separate unsolved claim in the public manuscript. IMIA has not itself reproduced the 19,775-module build or 48-check protocol.
