# SAT Structural Engine Ω v2 — exact-width and adversarial laboratory

**Status:** implementation increment; exploratory software, not a complexity result.

## Scope

This increment adds three independently testable instruments:

1. **Graph construction:** primal and bipartite incidence graphs derived from normalized CNF, retaining isolated declared variables.
2. **Bounded exact treewidth:** exhaustive elimination-order branch-and-bound with a greedy elimination-order upper bound. A completed search returns an exact treewidth value and a replayable elimination-order certificate. A size limit or exhausted node budget returns NOT_ATTEMPTED or BUDGET_EXHAUSTED; neither is an exact result.
3. **Adversarial and reduction-stability experiments:** a concrete pair of non-isomorphic graphs (K3,3 and the triangular prism) with the same v1 descriptor fingerprint, plus representation transformations whose descriptor behavior is measured.

## Mathematical contract

For a finite undirected graph, an elimination order repeatedly removes a vertex and adds fill edges between all its remaining neighbors. The width of the order is the maximum number of remaining neighbors at any elimination. Treewidth is the minimum width over all elimination orders.

The exact search prunes a branch once its current width is at least the best known valid upper bound: that branch cannot improve the incumbent. If all potentially improving branches are exhausted, the incumbent is optimal. If the node budget is exhausted, the algorithm returns no exact width.

The returned order is a certificate for an **upper bound**. Optimality follows from completion of the bounded exhaustive search; the order alone does not prove optimality. The implementation is exponential and intended for small graphs only.

## Adversarial collision result

K3,3 and the triangular prism are non-isomorphic 3-regular graphs on six vertices. Their graph encodings produce equal v1 structural fingerprints because the descriptor records coarse degree/component/cycle statistics rather than complete graph structure. K3,3 is bipartite; the triangular prism contains triangles. This is a constructive counterexample to descriptor completeness, not a defect in a claim that v1 never made.

## Reduction-stability protocol

The report distinguishes:
- variable renaming and clause permutation;
- tautology and duplicate-literal additions, which preserve the normalized core structure but intentionally change the full fingerprint because the normalization audit is part of that fingerprint;
- existential extension by a fresh variable constrained with a unit clause, which preserves satisfiability under projection but changes the representation fingerprint.

These experiments measure the selected transformations only. They do not establish invariance under arbitrary polynomial-time reductions or a complexity-theoretic invariant.

## Run and validate

~~~bash
pytest tests/test_p_vs_np_sat_width.py
ruff check src/imia/p_vs_np_sat_width.py tests/test_p_vs_np_sat_width.py
~~~

## Non-claims

This module is not a SAT solver. It does not establish hardness, proof lower bounds, circuit lower bounds, reduction invariance, P = NP, or P != NP. Treewidth is computed exactly only when the bounded search reports EXACT; every other status is non-exact or not attempted. CI success is software evidence, not a mathematical proof.
