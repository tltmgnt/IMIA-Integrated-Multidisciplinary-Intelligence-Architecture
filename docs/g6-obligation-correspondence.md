# G6 obligation correspondence

The caller supplies an ObligationBinding identifying the obligation, source,
candidate, theorem and result. assess_correspondence compares these identities
against the registry and execution statement and checks the obligation closure.

A match is only metadata consistency relative to the caller-supplied binding.
The mapping from theorem to mathematical statement must be independently
reviewed; this module cannot establish semantic equivalence. It does not
authenticate evidence or run Lean. All proof validity remains NOT_ASSESSED,
and registry states are unchanged.

Run tests/test_obligation_correspondence.py with the repository test suite.
