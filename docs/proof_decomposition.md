# Proposed proof decomposition

`assess(parent, proposals, discharged)` traverses the reachable proposal
graph. Each proposal identifies one parent, its proposed children, and
assumption identifiers. Multiple proposals for the same parent are rejected.
Unrelated proposals do not affect the result. Cycles are reported as paths;
this is not an enumeration of every possible cycle.

The caller supplies discharged assumption identifiers; this module does not
verify them. Reachability is not proof. The implication remains NOT_VERIFIED
even if no cycles or unresolved assumptions are found. No obligation state
is changed. Child obligations and their statements must be checked separately.
This is an initial structural model, not a proof checker or a proof generator.

Run `python -m unittest discover -s tests -p test_proof_decomposition.py -v`.
