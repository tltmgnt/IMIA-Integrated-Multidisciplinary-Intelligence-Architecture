# G6 obligation assessment

Assess an execution consistency result alongside a registry obligation and its
transitive dependencies. All reachable obligations remain unresolved; no state
is changed and proof validity is NOT_ASSESSED.

The caller must independently establish that the execution corresponds to the
obligation. This assessment does not establish that link, authenticate evidence,
run Lean, or verify a proof. Invalid registries and unknown obligations produce
errors. Run tests/test_obligation_assessment.py with the repository suite.
