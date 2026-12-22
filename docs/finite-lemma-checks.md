# Finite lemma checks

`imia.finite_lemma_check.check_finite` evaluates explicitly supplied predicates
on a Cartesian product of finite domains. It returns the first counterexample
in iteration order, the number of points checked, and the number satisfying
the hypothesis. A limit bounds the number of points evaluated, not predicate
runtime. Domains are materialized in memory; callers must supply finite inputs.

- COUNTEREXAMPLE: a point satisfies the hypothesis but not the conclusion.
- NO_COUNTEREXAMPLE: all supplied points were checked and at least one satisfied the hypothesis.
- VACUOUS: no supplied point satisfied the hypothesis.
- INCONCLUSIVE_LIMIT: the limit prevented exhaustive enumeration.

Predicate exceptions propagate rather than being treated as success. A finite
check is not a proof over an infinite domain, nor does it validate a natural
language statement or automatically translate a lemma candidate. This is a
standalone checker; integration with candidate records and source-reviewed
mathematical predicates remains future work. Tests exercise toy arithmetic only.
