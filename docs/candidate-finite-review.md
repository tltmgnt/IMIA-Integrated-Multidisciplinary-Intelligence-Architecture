# Candidate finite review

The candidate review adapter runs caller-supplied predicates against finite
domains and returns a report linked to the candidate ID and statement. It
rejects mismatched IDs. Reports retain the original review status and include
the finite result, witness if found, and an explicit NOT_ASSESSED proof status.

The caller must establish that the predicates faithfully encode the candidate.
A matching ID is not a semantic check. Results are not automatically persisted
or promoted to proof certificates. Exceptions propagate. Finite tests cannot
prove an unbounded claim. The included tests use toy integer predicates.

Next: connect a reviewed predicate registry and persisted evidence records to
the candidate generation and CI artifact pipeline.
