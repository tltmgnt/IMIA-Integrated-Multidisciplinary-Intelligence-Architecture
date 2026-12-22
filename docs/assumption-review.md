# Assumption dependency review

Assumption records contain an identity, statement, dependencies, evidence references, reviewer and status. assess_assumptions validates the entire registry and reports the dependency closure of requested assumptions in deterministic dependency order.

An accepted record is review-ready only when all dependencies are also accepted and review-ready. Pending and rejected records block dependents. Accepted records require evidence references and a reviewer. Unknown dependencies, cycles and duplicate identities are rejected.

Review status is supplied by the caller. This module does not authenticate reviewers, inspect evidence, establish truth, discharge mathematical assumptions, or promote proof obligations. The report explicitly leaves proof validity unassessed. An empty requested set is vacuously reviewed, not a proof.

Run the repository's standard unit test workflow.
