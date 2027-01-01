# EQ-01-L3 — ordered coordinate tuples and multi-index derivatives

**Disposition: finite combinatorial source added; aggregate Lean build repair in progress. Analytic correspondence remains OPEN.**

## Objective

Relate ordered coordinate evaluations of the iterated Fréchet derivative used by the frozen comparator to the coordinate multi-index derivatives in the Clay decay hypotheses. This is the missing identification needed before the finite-dimensional estimate in EQ-01-L2 can be applied to the exact Clay derivative family.

This note is a proof specification. It does not assert that the current Lean module proves the analytic correspondence.

## Finite combinatorial layer

Fix a domain dimension d and derivative order m. An ordered coordinate tuple is a function
\[
  i : \mathrm{Fin}(m) \to \mathrm{Fin}(d).
\]
Its multiplicity multi-index is
\[
  \alpha_j = \#\{k : \mathrm{Fin}(m) \mid i(k)=j\},
  \qquad j=1,\ldots,d.
\]
Then each \(\alpha_j\) is a natural number and
\(\sum_{j=1}^d \alpha_j=m\).

Conversely, every multi-index \(\alpha\in\mathbb N^d\) with total order m admits at least one ordered tuple having those multiplicities. The tuple is not unique: all permutations of the same multiset have the same multiplicity vector. The map from ordered tuples to multi-indices is therefore surjective, not injective.

The Lean source now contains both finite combinatorial directions:
1. every ordered tuple determines a multi-index of total order m;
2. every total-order-m multi-index has a realizing ordered tuple.

The converse theorem constructs a bijection between tuple positions and the dependent sum of Fin (alpha j), then reads the coordinate label from that bijection. This is a finite existence result only. The initial isolated Lean check did not establish aggregate-build validity. The aggregate build exposed dependent-fiber proof errors; a targeted repair is now on the PR branch and exact-head validation is pending.

## Analytic permutation layer

For a sufficiently smooth map \(g:\mathbb R^d\to\mathbb R^q\), the coordinate evaluation
\[
  D^m g(x)[e_{i(1)},\ldots,e_{i(m)}]
\]
agrees with the corresponding iterated coordinate partial derivative, with the order of coordinate directions represented by the tuple.

To identify all tuples having the same multiplicity multi-index, one additionally needs the relevant mixed-partial symmetry theorem under hypotheses that match the frozen comparator's regularity assumptions. The proof must state the exact differentiability order and continuity assumptions used; it must not silently assume symmetry for an arbitrary function or infer it solely from notation.

For the forcing field, the domain is \(\mathbb R^3\times[0,\infty)\). At t=0 the comparator uses an iterated within-derivative. The permutation/evaluation theorem must preserve that within-domain convention or discharge the separate EQ-01-L4 boundary obligation. No replacement by an unrestricted derivative at t=0 is permitted without an explicit extension theorem whose hypotheses and conclusion are checked.

## Norm and decay consequence

Once the ordered-tuple/multi-index identification is established, the L2 finite-dimensional estimate can compare the maximum coordinate multi-index derivative bound with the operator norm bound, with dimension factor \(d^{m/2}\). For each fixed m and spatial weight exponent K this factor is independent of x and t, so it can be absorbed into the existential multiplicative decay constant for that fixed pair (m,K). This does not yield a constant uniform in m.

Dimensions remain:
- initial velocity: d=3;
- space-time forcing: d=4.

## Remaining Lean proof obligations

1. Prove the finite tuple-to-multiplicity total-order identity.
2. Prove surjectivity onto finite multi-indices of total order m.
3. State the precise iterated-Fréchet evaluation theorem at basis vectors and connect it to the chosen coordinate-partial convention.
4. Prove permutation invariance only under explicit smoothness hypotheses; keep this separate from the combinatorial layer.
5. Provide a within-domain version for the forcing domain, or explicitly leave boundary points to EQ-01-L4.
6. Connect the resulting pointwise coordinate family to the decay quantifiers without introducing uniformity in m.

Before implementing the analytic layer, inspect the pinned Mathlib version and the exact definitions in the frozen comparator. Do not guess lemma names or import a theorem whose hypotheses are stronger than the target statement.

## TECT-X evidence boundary

- Analytic specification: recorded by this document.
- Finite combinatorial Lean source: aggregate build FAILED on PR head `26cdf7a8993b904d4d66baf85e5a8aa233d9c1e6`; targeted dependent-fiber proof repair is committed at `6a557007929fb13cddb9a094f759a3b9b4dd0e96`; fresh exact-head validation PENDING.
- Mixed-partial/permutation Lean proof: NOT RUN.
- Within-domain boundary equivalence: OPEN under EQ-01-L4.
- Independent review: NOT RUN.
- WP-01 exact equivalence: NOT ESTABLISHED.
- TECT-X: BLOCKED.
