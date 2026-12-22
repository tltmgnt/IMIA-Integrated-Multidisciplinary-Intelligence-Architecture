# G6 Lean axiom extraction
The extraction adapter reads one theorem-specific #print axioms report from
recorded stdout, checks the execution record digest and status, and rejects
missing, ambiguous, malformed or duplicate names. It supports axiom-free reports.
The review wrapper compares original and replay sets with declared roots and
requires the existing attested review gate. The existing closure policy requires
nonempty roots, so axiom-free results cannot yet pass that gate.

This is a transitive axiom set, not a full declaration dependency graph.
It does not establish source-to-target semantic equivalence, authenticate
stdout by itself, or independently validate Lean. A trusted runner and
authenticated execution evidence remain required. No claims are promoted.

Run the repository test suite and Lean checks in CI. Fixtures are synthetic;
a live Lean integration test and structured dependency extraction remain
future work.
